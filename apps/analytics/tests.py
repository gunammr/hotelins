from django.conf import settings
from django.db import connection
from django.db import transaction
from django.test import TestCase
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from django.contrib.auth import get_user_model

from apps.analysis.models import AnalysisJob, AnalysisResult, AspectSentiment
from apps.analysis.services import enqueue_review
from apps.analytics.services import get_analytics_data
from apps.hotels.models import Hotel
from apps.reviews.models import Review
from ml.schema import Aspect, Polarity, SCHEMA_VERSION


class AnalyticsServiceTests(TestCase):
    def setUp(self):
        self.hotel = Hotel.objects.create(name="Hotel analitik")

    def create_review(self, rating: int) -> tuple[Review, AnalysisJob]:
        review = Review.objects.create(
            hotel=self.hotel,
            rating=rating,
            review_text="Ulasan fixture untuk pengujian analitik.",
            source_type=Review.SourceType.WEB,
            reviewed_at=timezone.now(),
        )
        with transaction.atomic():
            job = enqueue_review(review)
        return review, job

    def add_result(
        self,
        review: Review,
        polarities: dict[str, str] | None = None,
        *,
        model_version: str | None = None,
        omit_aspect: bool = False,
    ) -> AnalysisResult:
        result = AnalysisResult.objects.create(
            review=review,
            review_version=review.version,
            model_version=model_version or settings.MODEL_VERSION,
            schema_version=SCHEMA_VERSION,
            processed_at=timezone.now(),
        )
        polarities = polarities or {}
        aspects = list(Aspect)
        if omit_aspect:
            aspects = aspects[:-1]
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
                for aspect in aspects
            ]
        )
        return result

    def test_summary_and_aspects_match_q1_1_manual_oracle(self):
        r1, j1 = self.create_review(5)
        self.add_result(
            r1,
            {
                "LOKASI": "POSITIF",
                "KEBERSIHAN": "POSITIF",
                "PELAYANAN": "NEGATIF",
                "HARGA": "POSITIF",
                "MAKANAN_MINUMAN": "NETRAL",
            },
        )
        j1.status = AnalysisJob.Status.DONE
        j1.save(update_fields=("status",))

        r2, j2 = self.create_review(3)
        self.add_result(
            r2,
            {
                "LOKASI": "NEGATIF",
                "KEBERSIHAN": "POSITIF",
                "KAMAR_FASILITAS": "POSITIF",
                "HARGA": "NETRAL",
                "FASILITAS_PENDUKUNG": "NEGATIF",
            },
        )
        j2.status = AnalysisJob.Status.DONE
        j2.save(update_fields=("status",))

        r3, j3 = self.create_review(1)
        self.add_result(
            r3,
            {
                "LOKASI": "NEGATIF",
                "PELAYANAN": "NEGATIF",
                "KAMAR_FASILITAS": "NEGATIF",
                "HARGA": "NEGATIF",
                "MAKANAN_MINUMAN": "NEGATIF",
            },
        )
        j3.status = AnalysisJob.Status.DONE
        j3.save(update_fields=("status",))

        self.create_review(4)
        r5, j5 = self.create_review(2)
        self.add_result(r5, model_version="old-model")
        j5.status = AnalysisJob.Status.DONE
        j5.save(update_fields=("status",))

        data = get_analytics_data()
        summary = data["summary"]

        self.assertEqual(summary["total_reviews"], 5)
        self.assertEqual(summary["analyzed_reviews"], 3)
        self.assertEqual(
            summary["analysis_counts"],
            {
                "done": 3,
                "pending": 1,
                "processing": 0,
                "failed": 0,
                "stale": 1,
            },
        )
        self.assertEqual(summary["coverage_pct"], 60.0)
        self.assertEqual(summary["average_rating"], 3.0)
        self.assertEqual(
            summary["rating_counts"],
            {
                "1": 1,
                "2": 1,
                "3": 1,
                "4": 1,
                "5": 1,
            },
        )
        self.assertEqual(summary["mention_count"], 15)
        self.assertEqual(
            summary["polarity_counts"],
            {
                "POSITIF": 5,
                "NEGATIF": 8,
                "NETRAL": 2,
            },
        )
        self.assertAlmostEqual(
            summary["polarity_percentages"]["POSITIF"],
            100 * 5 / 15,
        )
        self.assertAlmostEqual(
            summary["polarity_percentages"]["NEGATIF"],
            100 * 8 / 15,
        )
        self.assertAlmostEqual(
            summary["polarity_percentages"]["NETRAL"],
            100 * 2 / 15,
        )
        self.assertEqual(summary["satisfaction_pct"], 100 * 5 / 15)
        self.assertEqual(summary["complaint_reviews"], 3)
        self.assertEqual(summary["complaint_rate_pct"], 100.0)
        self.assertEqual(summary["urgent_reviews"], 1)

        expected_counts = {
            "LOKASI": (1, 2, 0, 0, 3),
            "KEBERSIHAN": (2, 0, 0, 1, 2),
            "PELAYANAN": (0, 2, 0, 1, 2),
            "KAMAR_FASILITAS": (1, 1, 0, 1, 2),
            "HARGA": (1, 1, 1, 0, 3),
            "MAKANAN_MINUMAN": (0, 1, 1, 1, 2),
            "FASILITAS_PENDUKUNG": (0, 1, 0, 2, 1),
        }
        expected_percentages = {
            "LOKASI": (100 / 3, 200 / 3, 0.0, 100.0),
            "KEBERSIHAN": (100.0, 0.0, 0.0, 200 / 3),
            "PELAYANAN": (0.0, 100.0, 0.0, 200 / 3),
            "KAMAR_FASILITAS": (50.0, 50.0, 0.0, 200 / 3),
            "HARGA": (100 / 3, 100 / 3, 100 / 3, 100.0),
            "MAKANAN_MINUMAN": (0.0, 50.0, 50.0, 200 / 3),
            "FASILITAS_PENDUKUNG": (0.0, 100.0, 0.0, 100 / 3),
        }
        for row in data["aspects"]:
            self.assertEqual(
                (
                    row["positive"],
                    row["negative"],
                    row["neutral"],
                    row["not_mentioned"],
                    row["mentioned"],
                ),
                expected_counts[row["aspect"]],
            )
            for field, expected in zip(
                (
                    "positive_pct",
                    "negative_pct",
                    "neutral_pct",
                    "mention_rate_pct",
                ),
                expected_percentages[row["aspect"]],
                strict=True,
            ):
                self.assertAlmostEqual(row[field], expected)

    def test_unmentioned_aspects_return_null_sentiment_percentages(self):
        review, _ = self.create_review(4)
        self.add_result(review)

        data = get_analytics_data()

        self.assertEqual(data["summary"]["mention_count"], 0)
        self.assertIsNone(data["summary"]["satisfaction_pct"])
        self.assertEqual(
            data["summary"]["polarity_percentages"],
            {
                "POSITIF": None,
                "NEGATIF": None,
                "NETRAL": None,
            },
        )
        for row in data["aspects"]:
            self.assertEqual(row["mentioned"], 0)
            self.assertEqual(row["not_mentioned"], 1)
            self.assertIsNone(row["positive_pct"])
            self.assertIsNone(row["negative_pct"])
            self.assertIsNone(row["neutral_pct"])
            self.assertEqual(row["mention_rate_pct"], 0.0)

    def test_incomplete_current_result_is_counted_as_stale(self):
        review, job = self.create_review(3)
        self.add_result(review, omit_aspect=True)
        job.status = AnalysisJob.Status.DONE
        job.save(update_fields=("status",))

        data = get_analytics_data()

        self.assertEqual(data["summary"]["analyzed_reviews"], 0)
        self.assertEqual(data["summary"]["analysis_counts"]["stale"], 1)
        self.assertEqual(data["summary"]["analysis_counts"]["done"], 0)

    def test_analytics_inputs_are_read_in_one_snapshot_query(self):
        review, job = self.create_review(5)
        self.add_result(review, {"LOKASI": Polarity.POSITIF.name})
        job.status = AnalysisJob.Status.DONE
        job.save(update_fields=("status",))
        self.create_review(3)

        with CaptureQueriesContext(connection) as queries:
            data = get_analytics_data()

        select_queries = [
            query
            for query in queries
            if query["sql"].lstrip().upper().startswith("SELECT")
        ]
        summary = data["summary"]
        self.assertEqual(len(select_queries), 1)
        self.assertEqual(summary["total_reviews"], 2)
        self.assertEqual(summary["analyzed_reviews"], 1)
        self.assertEqual(sum(summary["analysis_counts"].values()), 2)

    def test_empty_dataset_returns_null_rates_and_zero_counts(self):
        data = get_analytics_data()

        self.assertEqual(data["summary"]["total_reviews"], 0)
        self.assertIsNone(data["summary"]["coverage_pct"])
        self.assertIsNone(data["summary"]["average_rating"])
        self.assertIsNone(data["summary"]["complaint_rate_pct"])
        self.assertEqual(sum(data["summary"]["analysis_counts"].values()), 0)
        self.assertEqual(sum(data["summary"]["rating_counts"].values()), 0)
        for row in data["aspects"]:
            self.assertIsNone(row["mention_rate_pct"])

    def test_trends_and_by_rating_use_current_results_and_unknown_dates(self):
        reviewed, job = self.create_review(5)
        self.add_result(reviewed, {"LOKASI": Polarity.POSITIF.name})
        job.status = AnalysisJob.Status.DONE
        job.save(update_fields=("status",))
        unknown_date, _ = self.create_review(4)
        unknown_date.reviewed_at = None
        unknown_date.save(update_fields=("reviewed_at",))

        data = get_analytics_data()
        current_month = timezone.localtime(timezone.now()).strftime("%Y-%m")
        current_trend = next(
            month
            for month in data["trends"]["months"]
            if month["month"] == current_month
        )
        rating_five = data["by_rating"][4]
        rating_four = data["by_rating"][3]

        self.assertEqual(data["trends"]["unknown_date_count"], 1)
        self.assertEqual(current_trend["analyzed_reviews"], 1)
        self.assertEqual(current_trend["mention_count"], 1)
        self.assertEqual(current_trend["polarity_counts"]["POSITIF"], 1)
        self.assertEqual(current_trend["polarity_percentages"]["POSITIF"], 100.0)
        self.assertEqual(rating_five["review_count"], 1)
        self.assertEqual(rating_five["analyzed_reviews"], 1)
        self.assertEqual(rating_five["mention_count"], 1)
        self.assertEqual(rating_five["polarity_counts"]["POSITIF"], 1)
        self.assertEqual(rating_four["review_count"], 1)
        self.assertEqual(rating_four["analyzed_reviews"], 0)
        self.assertIsNone(rating_four["polarity_percentages"]["POSITIF"])

    @override_settings(ROOT_URLCONF="apps.analytics.api_urls")
    def test_staff_analytics_endpoints_follow_response_contract(self):
        review, job = self.create_review(5)
        self.add_result(review, {"LOKASI": Polarity.POSITIF.name})
        job.status = AnalysisJob.Status.DONE
        job.save(update_fields=("status",))
        user = get_user_model().objects.create_user(
            username="analytics-staff",
            password="test-password",
            is_staff=True,
        )
        self.client.force_login(user)

        endpoints = {
            "/summary/": "summary",
            "/aspects/": "aspects",
            "/trends/": "trends",
            "/by-rating/": "by_rating",
        }
        for endpoint, resource in endpoints.items():
            with self.subTest(endpoint=endpoint):
                response = self.client.get(endpoint)
                self.assertEqual(response.status_code, 200)
                payload = response.json()
                self.assertEqual(payload["meta"]["schema_version"], SCHEMA_VERSION)
                self.assertEqual(
                    payload["meta"]["model_version"], settings.MODEL_VERSION
                )
                if resource == "summary":
                    self.assertEqual(payload["data"]["total_reviews"], 1)
                elif resource == "aspects":
                    self.assertEqual(len(payload["data"]), len(Aspect))
                elif resource == "trends":
                    self.assertEqual(len(payload["data"]["months"]), 6)
                    self.assertEqual(payload["data"]["unknown_date_count"], 0)
                else:
                    self.assertEqual(len(payload["data"]), 5)
                    self.assertEqual(payload["data"][4]["rating"], 5)

    @override_settings(ROOT_URLCONF="apps.analytics.api_urls")
    def test_analytics_filter_matches_aspect_and_polarity_on_same_result(self):
        negative_location, negative_job = self.create_review(5)
        self.add_result(
            negative_location,
            {
                "LOKASI": Polarity.NEGATIF.name,
                "KEBERSIHAN": Polarity.POSITIF.name,
            },
        )
        negative_job.status = AnalysisJob.Status.DONE
        negative_job.save(update_fields=("status",))
        positive_location, positive_job = self.create_review(4)
        self.add_result(
            positive_location,
            {
                "LOKASI": Polarity.POSITIF.name,
                "KEBERSIHAN": Polarity.NEGATIF.name,
            },
        )
        positive_job.status = AnalysisJob.Status.DONE
        positive_job.save(update_fields=("status",))
        user = get_user_model().objects.create_user(
            username="analytics-filter-staff",
            password="test-password",
            is_staff=True,
        )
        self.client.force_login(user)

        response = self.client.get(
            "/summary/",
            {"aspect": "LOKASI", "polarity": "NEGATIF"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["total_reviews"], 1)
        self.assertEqual(response.json()["data"]["mention_count"], 1)
        self.assertEqual(response.json()["data"]["polarity_counts"]["NEGATIF"], 1)
        self.assertEqual(response.json()["data"]["satisfaction_pct"], 0.0)
        self.assertEqual(
            response.json()["meta"]["filters"],
            {"aspect": "LOKASI", "polarity": "NEGATIF"},
        )

    @override_settings(ROOT_URLCONF="apps.analytics.api_urls")
    def test_analytics_api_requires_staff_and_rejects_bad_filters(self):
        unauthenticated = self.client.get("/summary/")
        self.assertEqual(unauthenticated.status_code, 401)

        user = get_user_model().objects.create_user(
            username="analytics-nonstaff",
            password="test-password",
        )
        self.client.force_login(user)
        forbidden = self.client.get("/summary/")
        self.assertEqual(forbidden.status_code, 403)

        user.is_staff = True
        user.save(update_fields=("is_staff",))
        method_not_allowed = self.client.post("/summary/")
        self.assertEqual(method_not_allowed.status_code, 405)
        self.assertEqual(method_not_allowed["Allow"], "GET")

        invalid = self.client.get("/summary/", {"rating": "6"})
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("rating", invalid.json()["error"]["fields"])
