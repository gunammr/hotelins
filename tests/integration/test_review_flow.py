import json
import uuid
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import (
    Client,
    SimpleTestCase,
    TestCase,
    TransactionTestCase,
    override_settings,
)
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

    def test_submit_stores_source_text_without_model_preprocessing(self):
        source_text = "KAMAR 12 TIDAK bagus! https://hotel.test/x"
        response = self.post_review({**self.payload, "text": source_text})

        self.assertEqual(response.status_code, 201)
        review = Review.objects.get(pk=response.json()["data"]["id"])
        self.assertEqual(review.review_text, source_text)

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


class ImportFileParsingTests(SimpleTestCase):
    def test_csv_bom_json_array_and_jsonl_are_parsed(self):
        from apps.reviews.imports import _parse_records

        csv_headers, csv_records = _parse_records(
            b"\xef\xbb\xbfrating,text\n4,Kamar nyaman dan bersih.\n",
            ".csv",
        )
        self.assertEqual(csv_headers, ["rating", "text"])
        self.assertEqual(csv_records[0]["rating"], "4")

        json_headers, json_records = _parse_records(
            b'[{"rating":4,"text":"Kamar nyaman dan bersih."}]',
            ".json",
        )
        self.assertEqual(json_headers, ["rating", "text"])
        self.assertEqual(json_records[0]["rating"], 4)

        jsonl_headers, jsonl_records = _parse_records(
            b'{"rating":4,"text":"Kamar nyaman dan bersih."}\n',
            ".jsonl",
        )
        self.assertEqual(jsonl_headers, ["rating", "text"])
        self.assertEqual(len(jsonl_records), 1)

    def test_parser_rejects_malformed_input_and_obeys_configured_limits(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        from apps.reviews.imports import (
            ImportRequestError,
            _parse_records,
            _read_upload,
        )

        with self.assertRaises(ImportRequestError):
            _parse_records(b'rating,text\n4,"broken\n', ".csv")
        with override_settings(IMPORT_MAX_ROWS=1):
            with self.assertRaises(ImportRequestError):
                _parse_records(
                    b"rating,text\n4,First review text\n5,Second review text\n",
                    ".csv",
                )
        with override_settings(IMPORT_MAX_BYTES=9):
            upload = SimpleUploadedFile("reviews.csv", b"0123456789")
            with self.assertRaises(ImportRequestError):
                _read_upload(upload)


class ReviewAdminAndImportFlowTests(TransactionTestCase):
    def setUp(self):
        self.hotel = Hotel.objects.create(name="Hotel admin")
        self.admin = get_user_model().objects.create_user(
            username="review-admin",
            password="secure-test-password",
            is_staff=True,
        )
        self.client.force_login(self.admin)
        self.admin_reviews_url = reverse("reviews_admin_api:admin_reviews")
        self.public_reviews_url = reverse("reviews_api:reviews")

    def json_request(self, method, url, payload):
        return getattr(self.client, method)(
            url,
            data=json.dumps(payload),
            content_type="application/json",
        )

    def create_admin_review(self, *, rating=4, text="Kamar nyaman dan bersih."):
        response = self.json_request(
            "post",
            self.admin_reviews_url,
            {"rating": rating, "text": text, "guest_name": "Dita"},
        )
        self.assertEqual(response.status_code, 201)
        return response.json()["data"]

    def test_admin_api_requires_active_staff_session_and_csrf(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        anonymous = Client().get(self.admin_reviews_url)
        self.assertEqual(anonymous.status_code, 401)

        guest = get_user_model().objects.create_user(
            username="review-guest",
            password="secure-test-password",
        )
        guest_client = Client()
        guest_client.force_login(guest)
        forbidden = guest_client.get(self.admin_reviews_url)
        self.assertEqual(forbidden.status_code, 403)

        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.admin)
        csrf_blocked = csrf_client.post(
            self.admin_reviews_url,
            data=json.dumps({"rating": 4, "text": "Ulasan admin tanpa token CSRF."}),
            content_type="application/json",
        )
        self.assertEqual(csrf_blocked.status_code, 403)
        self.assertEqual(csrf_blocked.json()["error"]["code"], "csrf_failed")

        unsupported = self.client.post(
            reverse("reviews_admin_api:admin_import_preview"),
            {
                "file": SimpleUploadedFile("reviews.txt", b"not an import file"),
                "mapping": json.dumps({"rating": "rating", "text": "text"}),
            },
        )
        self.assertEqual(unsupported.status_code, 400)

    def test_admin_crud_version_conflict_and_failed_job_retry(self):
        from apps.analytics.services import get_analytics_data
        from apps.analysis.models import AnalysisJob

        from apps.reviews.models import Review

        created = self.create_admin_review()
        review_id = created["id"]
        detail_url = reverse(
            "reviews_admin_api:admin_review_detail", kwargs={"review_id": review_id}
        )
        retry_url = reverse(
            "reviews_admin_api:admin_review_retry", kwargs={"review_id": review_id}
        )

        detail = self.client.get(detail_url)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["data"]["analysis_status"], "pending")

        updated = self.json_request(
            "patch",
            detail_url,
            {"version": 1, "rating": 3, "text": "Kamar diperbarui menjadi nyaman."},
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["data"]["version"], 2)
        self.assertEqual(updated.json()["data"]["analysis_status"], "pending")

        stale = self.json_request(
            "patch",
            detail_url,
            {"version": 1, "rating": 2},
        )
        self.assertEqual(stale.status_code, 409)

        review = Review.objects.get(pk=review_id)
        job = review.analysis_job
        job.status = AnalysisJob.Status.FAILED
        job.attempts = 3
        job.error_code = "predictor_error"
        job.save(update_fields=("status", "attempts", "error_code"))
        failed_summary = get_analytics_data()["summary"]
        self.assertEqual(failed_summary["analysis_counts"]["failed"], 1)
        self.assertEqual(failed_summary["analyzed_reviews"], 0)

        retried = self.client.post(
            retry_url, data="{}", content_type="application/json"
        )
        self.assertEqual(retried.status_code, 202)
        job.refresh_from_db()
        self.assertEqual(job.status, AnalysisJob.Status.PENDING)
        self.assertEqual(job.attempts, 0)
        self.assertEqual(job.error_code, "")
        retried_summary = get_analytics_data()["summary"]
        self.assertEqual(retried_summary["analysis_counts"]["pending"], 1)
        self.assertEqual(retried_summary["analysis_counts"]["failed"], 0)
        self.assertEqual(retried_summary["analyzed_reviews"], 0)

        deleted = self.client.delete(detail_url)
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Review.objects.filter(pk=review_id).exists())

    def test_import_preview_commit_is_idempotent_and_tracks_rows(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        from apps.analysis.models import AnalysisJob
        from apps.reviews.models import ImportBatch, Review

        mapping = {
            "guest_name": "guest",
            "rating": "stars",
            "text": "review",
            "source_review_id": "external_id",
        }
        content = (
            "guest,stars,review,external_id\n"
            "Dita,5,Kamar nyaman dan bersih sekali,source-1\n"
            "Dita,4,Ulasan kedua dengan id sama,source-1\n"
            "Eka,6,Rating ini tidak valid,source-3\n"
        )
        preview_url = reverse("reviews_admin_api:admin_import_preview")
        preview = self.client.post(
            preview_url,
            {
                "file": SimpleUploadedFile("reviews.csv", content.encode()),
                "mapping": json.dumps(mapping),
            },
        )
        self.assertEqual(preview.status_code, 200)
        preview_data = preview.json()["data"]
        self.assertEqual(preview_data["total_rows"], 3)
        self.assertEqual(preview_data["accepted"], 1)
        self.assertEqual(preview_data["duplicate"], 1)
        self.assertEqual(preview_data["invalid"], 1)
        self.assertEqual(Review.objects.count(), 0)

        batch_id = preview_data["batch_id"]
        commit_url = reverse(
            "reviews_admin_api:admin_import_commit", kwargs={"batch_id": batch_id}
        )
        commit_payload = {
            "commit_token": preview_data["commit_token"],
            "mapping": mapping,
            "hotel_id": str(self.hotel.pk),
        }
        committed = self.json_request("post", commit_url, commit_payload)
        self.assertEqual(committed.status_code, 201)
        committed_data = committed.json()["data"]
        self.assertEqual(committed_data["state"], ImportBatch.State.COMMITTED)
        self.assertEqual(committed_data["accepted"], 1)
        self.assertEqual(committed_data["duplicate"], 1)
        self.assertEqual(committed_data["invalid"], 1)
        review = Review.objects.get()
        self.assertEqual(str(review.import_batch_id), batch_id)
        self.assertEqual(review.source_review_id, "source-1")
        self.assertEqual(review.analysis_job.status, AnalysisJob.Status.PENDING)
        batch = ImportBatch.objects.get(pk=batch_id)
        self.assertEqual(batch.preview_data, [])
        repeated = self.json_request("post", commit_url, commit_payload)
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(repeated.json()["data"]["accepted"], 1)
        self.assertEqual(Review.objects.count(), 1)

    def test_expired_import_preview_payload_is_purged(self):
        from datetime import timedelta

        from apps.reviews.imports import purge_expired_import_previews
        from apps.reviews.models import ImportBatch

        batch = ImportBatch.objects.create(
            uploader=self.admin,
            filename="expired.csv",
            file_hash="0" * 64,
            preview_data=[{"text": "temporary preview data"}],
            expires_at=timezone.now() - timedelta(seconds=1),
        )
        deleted = purge_expired_import_previews()
        batch.refresh_from_db()
        self.assertEqual(deleted, 1)
        self.assertEqual(batch.state, ImportBatch.State.REJECTED)
        self.assertEqual(batch.preview_data, [])

    def test_mixed_hotel_import_is_rejected_as_a_whole_file(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        from apps.reviews.models import ImportBatch, Review

        content = (
            "stars,review,hotel\n"
            "4,Kamar nyaman pada hotel aktif,Hotel admin\n"
            "5,Ulasan ini berasal dari hotel lain,Hotel lain\n"
        )
        preview = self.client.post(
            reverse("reviews_admin_api:admin_import_preview"),
            {
                "file": SimpleUploadedFile("mixed.csv", content.encode()),
                "mapping": json.dumps(
                    {"rating": "stars", "text": "review", "hotel": "hotel"}
                ),
            },
        )
        self.assertEqual(preview.status_code, 200)
        data = preview.json()["data"]
        self.assertEqual(data["state"], ImportBatch.State.REJECTED)
        self.assertEqual(data["total_rows"], 2)
        self.assertEqual(data["accepted"], 0)
        self.assertEqual(data["invalid"], 2)
        self.assertNotIn("commit_token", data)
        self.assertEqual(Review.objects.count(), 0)

    def test_json_array_preview_ignores_dataset_labels_and_warns_on_weak_dedup(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        from apps.reviews.models import Review

        preview = self.client.post(
            reverse("reviews_admin_api:admin_import_preview"),
            {
                "file": SimpleUploadedFile(
                    "reviews.json",
                    json.dumps(
                        [
                            {
                                "stars": 4,
                                "comment": "Kamar nyaman dengan pelayanan ramah.",
                                "gold_sentiment": "POSITIF",
                            }
                        ]
                    ).encode(),
                ),
                "mapping": json.dumps({"rating": "stars", "text": "comment"}),
            },
        )
        self.assertEqual(preview.status_code, 200)
        data = preview.json()["data"]
        self.assertEqual(data["accepted"], 1)
        self.assertEqual(data["ignored_label_columns"], ["gold_sentiment"])
        self.assertEqual(data["warnings"][0]["code"], "dedup_collision_possible")
        self.assertEqual(Review.objects.count(), 0)

    def test_admin_list_and_export_share_filters_and_neutralize_csv_formulas(self):
        import csv
        import io

        from apps.reviews.models import Review

        formula_review = self.create_admin_review(
            text='=HYPERLINK("https://example.test") review text'
        )
        self.create_admin_review(text="Ulasan biasa untuk kamar nyaman.")
        filtered = self.client.get(self.admin_reviews_url, {"q": "HYPERLINK"})
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(filtered.json()["meta"]["total"], 1)
        self.assertEqual(filtered.json()["data"][0]["id"], formula_review["id"])

        export_url = reverse("reviews_admin_api:admin_review_export")
        exported = self.client.get(
            export_url,
            {"rating": "4", "page_size": "1", "format": "csv"},
        )
        self.assertEqual(exported.status_code, 200)
        rows = list(csv.DictReader(io.StringIO(exported.content.decode("utf-8"))))
        self.assertEqual(len(rows), 2)
        self.assertTrue(
            rows[0]["text"].startswith("'=HYPERLINK")
            or rows[1]["text"].startswith("'=HYPERLINK")
        )
        json_export = self.client.get(export_url, {"q": "HYPERLINK", "format": "json"})
        self.assertEqual(json_export.status_code, 200)
        self.assertEqual(json_export.json()["data"][0]["id"], formula_review["id"])
        self.assertIn("schema_version", json_export.json()["meta"])
        self.assertEqual(Review.objects.count(), 2)

    def test_submit_edit_delete_import_keep_analytics_and_job_status_consistent(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        from apps.analytics.services import get_analytics_data
        from apps.reviews.models import Review

        submitted = self.client.post(
            self.public_reviews_url,
            data=json.dumps(
                {"rating": 5, "text": "Pelayanan sangat ramah dan kamar bersih."}
            ),
            content_type="application/json",
            HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
        )
        self.assertEqual(submitted.status_code, 201)
        review_id = submitted.json()["data"]["id"]
        review = Review.objects.get(pk=review_id)
        result = AnalysisResult.objects.create(
            review=review,
            review_version=review.version,
            model_version=settings.MODEL_VERSION,
            schema_version=SCHEMA_VERSION,
            processed_at=timezone.now(),
        )
        AspectSentiment.objects.bulk_create(
            [
                AspectSentiment(
                    result=result,
                    aspect=aspect.name,
                    polarity=(
                        Polarity.POSITIF.name
                        if aspect is Aspect.PELAYANAN
                        else Polarity.TIDAK_DISEBUT.name
                    ),
                )
                for aspect in Aspect
            ]
        )
        job = review.analysis_job
        job.status = AnalysisJob.Status.DONE
        job.save(update_fields=("status", "updated_at"))
        detail_url = reverse(
            "reviews_admin_api:admin_review_detail", kwargs={"review_id": review_id}
        )
        completed_detail = self.client.get(detail_url)
        self.assertEqual(
            completed_detail.json()["data"]["analysis_status"],
            AnalysisJob.Status.DONE,
        )
        self.assertEqual(
            completed_detail.json()["data"]["analysis"]["model_version"],
            settings.MODEL_VERSION,
        )
        analyzed = get_analytics_data()["summary"]
        self.assertEqual(analyzed["analysis_counts"]["done"], 1)
        self.assertEqual(analyzed["analyzed_reviews"], 1)

        edited = self.json_request(
            "patch",
            detail_url,
            {"version": 1, "text": "Pelayanan diperbarui menjadi sangat ramah."},
        )
        self.assertEqual(edited.status_code, 200)
        self.assertEqual(edited.json()["data"]["analysis_status"], "pending")
        pending = get_analytics_data()["summary"]
        self.assertEqual(pending["analysis_counts"]["pending"], 1)
        self.assertEqual(pending["analyzed_reviews"], 0)
        deleted = self.client.delete(detail_url)
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(get_analytics_data()["summary"]["total_reviews"], 0)

        mapping = {"rating": "rating", "text": "text"}
        preview = self.client.post(
            reverse("reviews_admin_api:admin_import_preview"),
            {
                "file": SimpleUploadedFile(
                    "review.jsonl",
                    b'{"rating":4,"text":"Ulasan impor menunggu worker."}\n',
                ),
                "mapping": json.dumps(mapping),
            },
        )
        self.assertEqual(preview.status_code, 200)
        preview_data = preview.json()["data"]
        self.assertEqual(
            preview_data["warnings"][0]["code"], "dedup_collision_possible"
        )
        commit = self.json_request(
            "post",
            reverse(
                "reviews_admin_api:admin_import_commit",
                kwargs={"batch_id": preview_data["batch_id"]},
            ),
            {
                "commit_token": preview_data["commit_token"],
                "mapping": mapping,
                "hotel_id": str(self.hotel.pk),
            },
        )
        self.assertEqual(commit.status_code, 201)
        imported = Review.objects.get()
        self.assertIsNone(imported.reviewed_at)
        summary = get_analytics_data()["summary"]
        self.assertEqual(summary["total_reviews"], 1)
        self.assertEqual(summary["analysis_counts"]["pending"], 1)
        self.assertEqual(summary["analysis_counts"]["stale"], 0)
