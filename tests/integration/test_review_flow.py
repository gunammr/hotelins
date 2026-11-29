import json
import uuid
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from apps.analysis.models import AnalysisJob, AnalysisResult, AspectSentiment
from apps.analysis.services import enqueue_review
from apps.hotels.models import Hotel
from apps.reviews.models import Review, SubmissionReceipt
from apps.reviews.services import (
    ReviewVersionConflict,
    create_review,
    delete_review,
    update_review,
)
from ml.schema import Aspect, Polarity, SCHEMA_VERSION


class AccountAuthenticationTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(
            username="operator",
            password="secure-test-password",
            is_staff=True,
        )

    def test_login_get_renders_accessible_form(self):
        response = self.client.get(reverse("accounts:login"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/login.html")
        self.assertContains(response, 'for="id_username"')
        self.assertContains(response, 'for="id_password"')
        self.assertContains(response, "Tidak ada pendaftaran publik.")

    def test_login_uses_django_session_and_redirects_to_dashboard(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "operator", "password": "secure-test-password"},
        )

        self.assertEqual(response.status_code, 302)
        dashboard_url = reverse("analytics:dashboard_home")
        self.assertEqual(response["Location"], dashboard_url)
        self.assertEqual(
            self.client.session["_auth_user_id"],
            str(self.user.pk),
        )
        dashboard_response = self.client.get(dashboard_url)
        self.assertEqual(dashboard_response.status_code, 200)
        self.assertTemplateUsed(
            dashboard_response,
            "dashboard/analytics/home.html",
        )

    def test_non_staff_user_cannot_login(self):
        user_model = get_user_model()
        user_model.objects.create_user(
            username="guest",
            password="secure-test-password",
        )

        response = self.client.post(
            reverse("accounts:login"),
            {"username": "guest", "password": "secure-test-password"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].non_field_errors())
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_requires_csrf(self):
        csrf_client = Client(enforce_csrf_checks=True)

        response = csrf_client.post(
            reverse("accounts:login"),
            {"username": "operator", "password": "secure-test-password"},
        )

        self.assertEqual(response.status_code, 403)

    def test_dashboard_redirects_anonymous_user_to_login(self):
        response = self.client.get(reverse("analytics:dashboard_home"))

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('analytics:dashboard_home')}",
            fetch_redirect_response=False,
        )

    def test_dashboard_rejects_non_staff_user(self):
        user_model = get_user_model()
        guest = user_model.objects.create_user(
            username="dashboard-guest",
            password="secure-test-password",
        )
        self.client.force_login(guest)

        response = self.client.get(reverse("analytics:dashboard_home"))

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            response["Location"].startswith(reverse("accounts:login")),
        )

    def test_logout_is_post_only_and_ends_session(self):
        self.client.force_login(self.user)

        get_response = self.client.get(reverse("accounts:logout"))
        post_response = self.client.post(reverse("accounts:logout"))

        self.assertEqual(get_response.status_code, 405)
        self.assertEqual(post_response.status_code, 302)
        self.assertEqual(
            post_response["Location"],
            reverse("accounts:login"),
        )
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_requires_csrf(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.user)

        response = csrf_client.post(reverse("accounts:logout"))

        self.assertEqual(response.status_code, 403)


class ReviewFlowTests(TestCase):
    def setUp(self):
        self.hotel = Hotel.objects.create(name="Hotel uji")
        self.url = reverse("reviews_api:reviews")
        self.payload = {
            "rating": 4,
            "text": "Kamarnya bersih dan pelayanannya ramah.",
            "guest_name": "  Dita  ",
        }

    def post_review(self, payload=None, *, key=None):
        return self.client.post(
            self.url,
            data=json.dumps(self.payload if payload is None else payload),
            content_type="application/json",
            HTTP_IDEMPOTENCY_KEY=str(key or uuid.uuid4()),
        )

    def add_complete_result(
        self,
        review: Review,
        polarities: dict[str, str] | None = None,
    ) -> AnalysisResult:
        result = AnalysisResult.objects.create(
            review=review,
            review_version=review.version,
            model_version=settings.MODEL_VERSION,
            schema_version=SCHEMA_VERSION,
            processed_at=timezone.now(),
        )
        polarities = polarities or {}
        AspectSentiment.objects.bulk_create(
            [
                AspectSentiment(
                    result=result,
                    aspect=aspect.name,
                    polarity=polarities.get(
                        aspect.name,
                        Polarity.TIDAK_DISEBUT.name,
                    ),
                )
                for aspect in Aspect
            ]
        )
        return result

    def test_submit_creates_review_receipt_and_pending_job(self):
        response = self.post_review()

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["meta"], {"schema_version": SCHEMA_VERSION})
        self.assertEqual(body["data"]["analysis_status"], AnalysisJob.Status.PENDING)
        review = Review.objects.get(pk=body["data"]["id"])
        self.assertEqual(review.hotel, self.hotel)
        self.assertEqual(review.guest_name, "Dita")
        self.assertEqual(review.source_type, Review.SourceType.WEB)
        self.assertIsNotNone(review.reviewed_at)
        self.assertEqual(review.version, 1)
        self.assertEqual(SubmissionReceipt.objects.get().review, review)
        job = AnalysisJob.objects.get(review=review)
        self.assertEqual(job.target_review_version, review.version)
        self.assertEqual(job.target_model_version, settings.MODEL_VERSION)

    def test_same_idempotency_key_replays_normalized_payload(self):
        key = uuid.uuid4()
        first = self.post_review(key=key)
        second = self.post_review(
            {
                "rating": 4,
                "text": f"  {self.payload['text']}  ",
                "guest_name": "Dita",
            },
            key=key,
        )

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.json()["data"]["id"], second.json()["data"]["id"])
        self.assertEqual(Review.objects.count(), 1)
        self.assertEqual(AnalysisJob.objects.count(), 1)

    def test_reusing_idempotency_key_with_different_payload_conflicts(self):
        key = uuid.uuid4()
        self.post_review(key=key)
        response = self.post_review(
            {**self.payload, "rating": 3},
            key=key,
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], "idempotency_conflict")
        self.assertEqual(Review.objects.count(), 1)
        self.assertEqual(AnalysisJob.objects.count(), 1)

    def test_invalid_input_creates_no_review_or_job(self):
        response = self.post_review({**self.payload, "rating": True})

        self.assertEqual(response.status_code, 400)
        self.assertIn("rating", response.json()["error"]["fields"])
        self.assertEqual(Review.objects.count(), 0)
        self.assertEqual(AnalysisJob.objects.count(), 0)
        self.assertEqual(SubmissionReceipt.objects.count(), 0)

    def test_missing_idempotency_key_is_rejected(self):
        response = self.client.post(
            self.url,
            data=json.dumps(self.payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("idempotency_key", response.json()["error"]["fields"])
        self.assertEqual(Review.objects.count(), 0)

    def test_missing_hotel_returns_explicit_unavailable_error(self):
        self.hotel.delete()

        response = self.post_review()

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["code"], "hotel_unavailable")
        self.assertEqual(Review.objects.count(), 0)

    def test_csrf_failure_is_returned_as_json(self):
        csrf_client = Client(enforce_csrf_checks=True)
        response = csrf_client.post(
            self.url,
            data=json.dumps(self.payload),
            content_type="application/json",
            HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "csrf_failed")

    def test_public_list_returns_pending_review_without_analysis(self):
        self.post_review()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["meta"]["total"], 1)
        item = response.json()["data"][0]
        self.assertEqual(item["guest_name"], "Dita")
        self.assertIsNone(item["analysis"])
        self.assertNotIn("analysis_status", item)
        self.assertNotIn("analysis_error_code", item)

    def test_public_filters_search_rating_and_local_review_date(self):
        self.post_review()
        today = timezone.localdate().isoformat()

        response = self.client.get(
            self.url,
            {
                "q": "dita",
                "rating": "4",
                "date_from": today,
                "date_to": today,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["meta"]["total"], 1)

    def test_public_list_serializes_only_a_complete_current_result(self):
        response = self.post_review()
        review = Review.objects.get(pk=response.json()["data"]["id"])
        self.add_complete_result(
            review,
            {Aspect.KEBERSIHAN.name: Polarity.POSITIF.name},
        )

        response = self.client.get(self.url)

        item = response.json()["data"][0]
        self.assertEqual(len(item["analysis"]["aspects"]), len(Aspect))
        self.assertEqual(
            item["analysis"]["aspects"][1],
            {
                "aspect": Aspect.KEBERSIHAN.name,
                "polarity": Polarity.POSITIF.name,
            },
        )
        self.assertFalse(item["analysis"]["complaint"])

    def test_aspect_and_polarity_filter_match_the_same_aspect(self):
        first = self.post_review()
        first_review = Review.objects.get(pk=first.json()["data"]["id"])
        self.add_complete_result(
            first_review,
            {
                Aspect.LOKASI.name: Polarity.NEGATIF.name,
                Aspect.KEBERSIHAN.name: Polarity.POSITIF.name,
            },
        )
        second = self.post_review(
            {**self.payload, "text": "Lokasinya bagus dan kamarnya nyaman."}
        )
        second_review = Review.objects.get(pk=second.json()["data"]["id"])
        self.add_complete_result(
            second_review,
            {
                Aspect.KEBERSIHAN.name: Polarity.NEGATIF.name,
            },
        )

        response = self.client.get(
            self.url,
            {
                "aspect": Aspect.KEBERSIHAN.name,
                "polarity": Polarity.NEGATIF.name,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["meta"]["total"], 1)
        self.assertEqual(response.json()["data"][0]["id"], str(second_review.pk))

    def test_analysis_filters_exclude_stale_results(self):
        response = self.post_review()
        review = Review.objects.get(pk=response.json()["data"]["id"])
        self.add_complete_result(
            review,
            {Aspect.KEBERSIHAN.name: Polarity.NEGATIF.name},
        )
        review.version += 1
        review.save(update_fields=("version",))

        response = self.client.get(
            self.url,
            {"complaint": "true"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["meta"]["total"], 0)
        self.assertIsNone(self.client.get(self.url).json()["data"][0]["analysis"])

    def test_complaint_false_excludes_unanalyzed_reviews(self):
        self.post_review()

        response = self.client.get(self.url, {"complaint": "false"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["meta"]["total"], 0)

    def test_public_list_hides_result_with_unsupported_schema(self):
        response = self.post_review()
        review = Review.objects.get(pk=response.json()["data"]["id"])
        result = self.add_complete_result(review)
        result.schema_version = "2.0"
        result.save(update_fields=("schema_version",))

        response = self.client.get(self.url)

        self.assertIsNone(response.json()["data"][0]["analysis"])

    def test_bad_filter_is_rejected(self):
        response = self.client.get(self.url, {"polarity": "TIDAK_DISEBUT"})

        self.assertEqual(response.status_code, 400)
        self.assertIn("polarity", response.json()["error"]["fields"])

    def test_update_increments_version_invalidates_result_and_requeues_job(self):
        response = self.post_review()
        review = Review.objects.get(pk=response.json()["data"]["id"])
        self.add_complete_result(review)
        job = review.analysis_job
        job.status = AnalysisJob.Status.PROCESSING
        job.attempts = 2
        job.claim_token = uuid.uuid4()
        job.locked_at = timezone.now()
        job.save(update_fields=("status", "attempts", "claim_token", "locked_at"))

        updated, changed = update_review(
            review.pk,
            {
                "rating": 3,
                "text": "Kamarnya nyaman dan kebersihannya sangat terjaga.",
                "guest_name": "Dita",
            },
            expected_version=1,
        )

        self.assertTrue(changed)
        self.assertEqual(updated.version, 2)
        self.assertFalse(AnalysisResult.objects.filter(review=review).exists())
        job.refresh_from_db()
        self.assertEqual(job.status, AnalysisJob.Status.PENDING)
        self.assertEqual(job.target_review_version, 2)
        self.assertEqual(job.attempts, 0)
        self.assertIsNone(job.claim_token)
        self.assertIsNone(job.locked_at)

    def test_noop_update_preserves_version_and_result(self):
        response = self.post_review()
        review = Review.objects.get(pk=response.json()["data"]["id"])
        result = self.add_complete_result(review)

        updated, changed = update_review(
            review.pk,
            {
                "rating": review.rating,
                "text": f"  {review.review_text} ",
                "guest_name": review.guest_name,
            },
            expected_version=review.version,
        )

        self.assertFalse(changed)
        self.assertEqual(updated.version, 1)
        self.assertTrue(AnalysisResult.objects.filter(pk=result.pk).exists())

    def test_update_rejects_stale_version(self):
        response = self.post_review()
        review = Review.objects.get(pk=response.json()["data"]["id"])

        with self.assertRaises(ReviewVersionConflict):
            update_review(
                review.pk,
                {**self.payload, "rating": 3},
                expected_version=2,
            )

    def test_delete_cascades_receipt_job_and_result(self):
        response = self.post_review()
        review = Review.objects.get(pk=response.json()["data"]["id"])
        result = self.add_complete_result(review)

        delete_review(review.pk, expected_version=review.version)

        self.assertFalse(Review.objects.filter(pk=review.pk).exists())
        self.assertFalse(SubmissionReceipt.objects.filter(review=review).exists())
        self.assertFalse(AnalysisJob.objects.filter(review=review).exists())
        self.assertFalse(AnalysisResult.objects.filter(pk=result.pk).exists())

    def test_list_paginates_with_stable_total(self):
        for index in range(3):
            self.post_review(
                {
                    "rating": 4,
                    "text": f"Ulasan kamar dan pelayanan nyaman nomor {index}.",
                }
            )

        response = self.client.get(self.url, {"page": "2", "page_size": "2"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["meta"]["total"], 3)
        self.assertEqual(response.json()["meta"]["page"], 2)
        self.assertEqual(len(response.json()["data"]), 1)


class ReviewTransactionRollbackTests(TestCase):
    def test_failed_enqueue_rolls_back_review_and_receipt(self):
        hotel = Hotel.objects.create(name="Hotel uji")
        with patch(
            "apps.reviews.services.enqueue_review",
            side_effect=RuntimeError("queue unavailable"),
        ):
            with self.assertRaises(RuntimeError):
                create_review(
                    {
                        "rating": 5,
                        "text": "Pelayanan ramah dan kamar sangat bersih.",
                    },
                    idempotency_key=uuid.uuid4(),
                )

        self.assertTrue(Hotel.objects.filter(pk=hotel.pk).exists())
        self.assertEqual(Review.objects.count(), 0)
        self.assertEqual(SubmissionReceipt.objects.count(), 0)
        self.assertEqual(AnalysisJob.objects.count(), 0)


class AnalysisEnqueueTransactionTests(TransactionTestCase):
    def test_enqueue_review_requires_the_callers_transaction(self):
        hotel = Hotel.objects.create(name="Hotel uji")
        review = Review.objects.create(
            hotel=hotel,
            rating=4,
            review_text="Kamar nyaman dengan pelayanan yang ramah.",
            source_type=Review.SourceType.WEB,
            reviewed_at=timezone.now(),
        )

        with self.assertRaises(RuntimeError):
            enqueue_review(review)
