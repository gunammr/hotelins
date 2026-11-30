import threading
import uuid
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from datetime import timedelta
from unittest.mock import patch

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import close_old_connections, connection, transaction
from django.db.models.functions import Now
from django.test import TransactionTestCase, skipUnlessDBFeature
from django.utils import timezone

from apps.analysis.jobs import (
    claim_next_job,
    complete_job,
    fail_job,
    retry_failed_job,
)
from apps.analysis.models import AnalysisJob, AnalysisResult, AspectSentiment
from apps.analysis.services import enqueue_review
from apps.analysis.worker import process_next_job
from apps.hotels.models import Hotel
from apps.reviews.models import Review
from apps.reviews.services import update_review
from ml.schema import Aspect, Polarity, SCHEMA_VERSION


def database_now():
    with connection.cursor() as cursor:
        cursor.execute("SELECT CURRENT_TIMESTAMP")
        return cursor.fetchone()[0]


def prediction(model_version: str) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "model_version": model_version,
        "aspects": [
            {"aspect": aspect.name, "polarity": Polarity.TIDAK_DISEBUT.name}
            for aspect in Aspect
        ],
    }


class FixturePredictor:
    def __init__(self, result: dict | None = None, error: Exception | None = None):
        self.result = result or prediction(settings.MODEL_VERSION)
        self.error = error
        self.texts = []

    def predict(self, texts: list[str]) -> list[dict]:
        self.texts = texts
        if self.error is not None:
            raise self.error
        return [self.result]


class WorkerFlowTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.hotel = Hotel.objects.create(name="Hotel worker")

    def create_job(self, text: str = "Ulasan kamar nyaman dan pelayanan ramah."):
        review = Review.objects.create(
            hotel=self.hotel,
            rating=4,
            review_text=text,
            source_type=Review.SourceType.WEB,
            reviewed_at=timezone.now(),
        )
        with transaction.atomic():
            job = enqueue_review(review)
        return review, job

    def test_worker_completes_job_with_exactly_seven_aspects(self):
        review, job = self.create_job()
        predictor = FixturePredictor()

        processed = process_next_job(
            predictor,
            lease_seconds=300,
            max_attempts=3,
        )

        self.assertTrue(processed)
        self.assertEqual(predictor.texts, [review.review_text])
        job.refresh_from_db()
        self.assertEqual(job.status, AnalysisJob.Status.DONE)
        self.assertEqual(job.attempts, 1)
        self.assertIsNone(job.claim_token)
        result = AnalysisResult.objects.get(review=review)
        self.assertEqual(result.review_version, review.version)
        self.assertEqual(result.model_version, settings.MODEL_VERSION)
        self.assertEqual(result.schema_version, SCHEMA_VERSION)
        self.assertEqual(
            list(
                AspectSentiment.objects.filter(result=result)
                .order_by("aspect")
                .values_list("polarity", flat=True)
            ).count(Polarity.TIDAK_DISEBUT.name),
            len(Aspect),
        )
        self.assertEqual(AspectSentiment.objects.filter(result=result).count(), 7)

    def test_claim_increments_attempt_and_recovers_expired_lease(self):
        review, job = self.create_job()

        first_claim = claim_next_job(lease_seconds=300, max_attempts=3)
        self.assertIsNotNone(first_claim)
        job.refresh_from_db()
        self.assertEqual(job.status, AnalysisJob.Status.PROCESSING)
        self.assertEqual(job.attempts, 1)

        AnalysisJob.objects.filter(pk=job.pk).update(
            locked_at=Now() - timedelta(seconds=301)
        )
        second_claim = claim_next_job(lease_seconds=300, max_attempts=3)

        self.assertIsNotNone(second_claim)
        self.assertEqual(second_claim.job_id, job.pk)
        self.assertNotEqual(second_claim.claim_token, first_claim.claim_token)
        job.refresh_from_db()
        self.assertEqual(job.attempts, 2)
        self.assertEqual(job.status, AnalysisJob.Status.PROCESSING)
        self.assertEqual(job.review_id, review.pk)

    def test_expired_final_attempt_becomes_failed(self):
        _, job = self.create_job()
        AnalysisJob.objects.filter(pk=job.pk).update(
            status=AnalysisJob.Status.PROCESSING,
            attempts=3,
            locked_at=Now() - timedelta(seconds=301),
            claim_token=uuid.uuid4(),
        )

        claim = claim_next_job(lease_seconds=300, max_attempts=3)

        self.assertIsNone(claim)
        job.refresh_from_db()
        self.assertEqual(job.status, AnalysisJob.Status.FAILED)
        self.assertEqual(job.error_code, "lease_expired")
        self.assertIsNone(job.claim_token)
        self.assertIsNone(job.locked_at)

    def test_temporary_failure_uses_contract_retry_delays(self):
        _, job = self.create_job()
        first_claim = claim_next_job(lease_seconds=300, max_attempts=3)
        before = database_now()

        self.assertTrue(
            fail_job(
                first_claim,
                error_code="temporary_error",
                retryable=True,
                max_attempts=3,
            )
        )

        job.refresh_from_db()
        self.assertEqual(job.status, AnalysisJob.Status.PENDING)
        self.assertEqual(job.error_code, "temporary_error")
        self.assertGreaterEqual(job.available_at, before + timedelta(seconds=29))
        self.assertLessEqual(
            job.available_at,
            before + timedelta(seconds=31),
        )
        self.assertIsNone(job.claim_token)
        self.assertIsNone(job.locked_at)
        self.assertIsNone(claim_next_job(lease_seconds=300, max_attempts=3))

        AnalysisJob.objects.filter(pk=job.pk).update(
            available_at=Now() - timedelta(seconds=1)
        )
        second_claim = claim_next_job(lease_seconds=300, max_attempts=3)
        self.assertEqual(second_claim.attempt, 2)
        before = database_now()
        self.assertTrue(
            fail_job(
                second_claim,
                error_code="temporary_error",
                retryable=True,
                max_attempts=3,
            )
        )
        job.refresh_from_db()
        self.assertGreaterEqual(job.available_at, before + timedelta(seconds=59))
        self.assertLessEqual(
            job.available_at,
            before + timedelta(seconds=61),
        )

        AnalysisJob.objects.filter(pk=job.pk).update(
            available_at=Now() - timedelta(seconds=1)
        )
        third_claim = claim_next_job(lease_seconds=300, max_attempts=3)
        self.assertEqual(third_claim.attempt, 3)
        self.assertTrue(
            fail_job(
                third_claim,
                error_code="temporary_error",
                retryable=True,
                max_attempts=3,
            )
        )
        job.refresh_from_db()
        self.assertEqual(job.status, AnalysisJob.Status.FAILED)
        self.assertEqual(job.attempts, 3)

    def test_invalid_prediction_fails_without_retry(self):
        _, job = self.create_job()
        invalid_prediction = prediction(settings.MODEL_VERSION)
        invalid_prediction["aspects"][0]["aspect"] = "UNKNOWN"

        processed = process_next_job(
            FixturePredictor(result=invalid_prediction),
            lease_seconds=300,
            max_attempts=3,
        )

        self.assertTrue(processed)
        job.refresh_from_db()
        self.assertEqual(job.status, AnalysisJob.Status.FAILED)
        self.assertEqual(job.error_code, "invalid_prediction")
        self.assertEqual(job.attempts, 1)
        self.assertFalse(AnalysisResult.objects.filter(review=job.review).exists())

    def test_stale_completion_after_review_edit_is_discarded(self):
        review, job = self.create_job()
        claim = claim_next_job(lease_seconds=300, max_attempts=3)

        updated, changed = update_review(
            review.pk,
            {
                "rating": review.rating,
                "text": "Ulasan baru tentang kamar nyaman dan pelayanan ramah.",
                "guest_name": review.guest_name,
            },
            expected_version=review.version,
        )

        self.assertTrue(changed)
        self.assertEqual(updated.version, review.version + 1)
        self.assertFalse(complete_job(claim, prediction(claim.model_version)))
        job.refresh_from_db()
        self.assertEqual(job.status, AnalysisJob.Status.PENDING)
        self.assertEqual(job.target_review_version, updated.version)
        self.assertIsNone(job.claim_token)
        self.assertFalse(AnalysisResult.objects.filter(review=review).exists())

    def test_failed_job_can_be_requeued_for_current_review_and_model(self):
        review, job = self.create_job()
        job.status = AnalysisJob.Status.FAILED
        job.attempts = 3
        job.error_code = "prediction_failed"
        job.save(update_fields=("status", "attempts", "error_code"))

        self.assertTrue(retry_failed_job(job.pk))

        job.refresh_from_db()
        self.assertEqual(job.status, AnalysisJob.Status.PENDING)
        self.assertEqual(job.target_review_version, review.version)
        self.assertEqual(job.target_model_version, settings.MODEL_VERSION)
        self.assertEqual(job.attempts, 0)
        self.assertEqual(job.error_code, "")

    def test_reanalyze_reviews_requeues_completed_review_without_old_result(self):
        review, job = self.create_job()
        self.assertTrue(
            process_next_job(FixturePredictor(), lease_seconds=300, max_attempts=3)
        )
        self.assertTrue(AnalysisResult.objects.filter(review=review).exists())

        call_command("reanalyze_reviews", "--all")

        job.refresh_from_db()
        self.assertEqual(job.status, AnalysisJob.Status.PENDING)
        self.assertEqual(job.target_review_version, review.version)
        self.assertEqual(job.target_model_version, settings.MODEL_VERSION)
        self.assertEqual(job.attempts, 0)
        self.assertFalse(AnalysisResult.objects.filter(review=review).exists())
        self.assertTrue(
            process_next_job(FixturePredictor(), lease_seconds=300, max_attempts=3)
        )
        self.assertTrue(AnalysisResult.objects.filter(review=review).exists())

    def test_reanalyze_reviews_rejects_old_claim_and_requires_all_flag(self):
        review, job = self.create_job()
        claim = claim_next_job(lease_seconds=300, max_attempts=3)

        with self.assertRaises(CommandError):
            call_command("reanalyze_reviews")
        call_command("reanalyze_reviews", "--all")

        self.assertFalse(complete_job(claim, prediction(claim.model_version)))
        job.refresh_from_db()
        self.assertEqual(job.status, AnalysisJob.Status.PENDING)
        self.assertIsNone(job.claim_token)
        self.assertFalse(AnalysisResult.objects.filter(review=review).exists())

    @skipUnlessDBFeature("has_select_for_update_skip_locked")
    def test_concurrent_claim_skips_a_locked_job_and_claims_another(self):
        _, first_job = self.create_job("Ulasan pertama tentang kamar bersih.")
        _, second_job = self.create_job("Ulasan kedua tentang pelayanan ramah.")
        AnalysisJob.objects.filter(pk=first_job.pk).update(
            available_at=Now() - timedelta(seconds=2)
        )
        AnalysisJob.objects.filter(pk=second_job.pk).update(
            available_at=Now() - timedelta(seconds=1)
        )

        started = threading.Event()

        def claim_on_separate_connection():
            close_old_connections()
            started.set()
            try:
                return claim_next_job(lease_seconds=300, max_attempts=3)
            finally:
                close_old_connections()

        executor = ThreadPoolExecutor(max_workers=1)
        future = None
        completed_while_locked = False
        claimed = None
        try:
            with transaction.atomic():
                AnalysisJob.objects.select_for_update().get(pk=first_job.pk)
                future = executor.submit(claim_on_separate_connection)
                self.assertTrue(started.wait(timeout=2))
                try:
                    claimed = future.result(timeout=2)
                    completed_while_locked = True
                except TimeoutError:
                    pass
            if future is not None and not completed_while_locked:
                claimed = future.result(timeout=3)
        finally:
            executor.shutdown(wait=True)

        self.assertTrue(completed_while_locked)
        self.assertEqual(claimed.job_id, second_job.pk)

    def test_completion_storage_is_atomic(self):
        review, job = self.create_job()
        claim = claim_next_job(lease_seconds=300, max_attempts=3)

        with patch(
            "apps.analysis.jobs.AspectSentiment.objects.bulk_create",
            side_effect=RuntimeError("simulated storage failure"),
        ):
            with self.assertRaisesRegex(RuntimeError, "simulated storage failure"):
                complete_job(claim, prediction(claim.model_version))

        job.refresh_from_db()
        self.assertEqual(job.status, AnalysisJob.Status.PROCESSING)
        self.assertFalse(AnalysisResult.objects.filter(review=review).exists())
        self.assertEqual(AspectSentiment.objects.count(), 0)
