from django.conf import settings
from django.db import connection
from django.db import transaction
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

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
