"""Opt-in Docker smoke using a trusted local IndoBERT bundle and test database."""

import json
import os
import unittest
import uuid

from django.test import TransactionTestCase, override_settings
from django.urls import reverse

from apps.analysis.models import AnalysisJob, AnalysisResult, AspectSentiment
from apps.analysis.worker import load_worker_predictor, process_next_job
from apps.analytics.services import get_analytics_data
from apps.hotels.models import Hotel
from apps.reviews.models import Review
from apps.reviews.services import update_review
from ml.schema import Aspect, SCHEMA_VERSION


@unittest.skipUnless(
    os.environ.get("HOTELINS_REAL_MODEL_SMOKE") == "1",
    "Requires an explicitly supplied trusted model bundle.",
)
@override_settings(MODEL_VERSION="indobert-m23")
class RealModelFlowTests(TransactionTestCase):
    def test_submit_worker_edit_and_analytics_use_current_prediction(self):
        hotel = Hotel.objects.create(name="Hotel smoke model")
        response = self.client.post(
            reverse("reviews_api:reviews"),
            data=json.dumps(
                {
                    "rating": 4,
                    "text": "Kamar bersih dan staf ramah.",
                    "guest_name": "Tamu Uji",
                }
            ),
            content_type="application/json",
            HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
        )
        self.assertEqual(response.status_code, 201)
        review = Review.objects.get(pk=response.json()["data"]["id"])
        job = AnalysisJob.objects.get(review=review)
        self.assertEqual(job.status, AnalysisJob.Status.PENDING)

        predictor = load_worker_predictor()
        self.assertTrue(process_next_job(predictor, lease_seconds=300, max_attempts=3))
        job.refresh_from_db()
        self.assertEqual(job.status, AnalysisJob.Status.DONE)
        self.assertEqual(job.attempts, 1)
        result = AnalysisResult.objects.get(review=review)
        self.assertEqual(result.schema_version, SCHEMA_VERSION)
        self.assertEqual(result.model_version, "indobert-m23")
        self.assertEqual(
            AspectSentiment.objects.filter(result=result).count(), len(Aspect)
        )
        public = self.client.get(reverse("reviews_api:reviews"))
        self.assertEqual(public.status_code, 200)
        published = public.json()["data"][0]["analysis"]
        self.assertEqual(published["model_version"], "indobert-m23")
        self.assertEqual(
            {item["aspect"] for item in published["aspects"]},
            set(Aspect.__members__),
        )
        summary = get_analytics_data(Review.objects.filter(hotel=hotel))["summary"]
        self.assertEqual(summary["total_reviews"], 1)
        self.assertEqual(summary["analyzed_reviews"], 1)

        edited, changed = update_review(
            review.pk,
            {
                "rating": review.rating,
                "text": "Lokasi sulit dijangkau, harga terlalu mahal.",
                "guest_name": review.guest_name,
            },
            expected_version=review.version,
        )
        self.assertTrue(changed)
        self.assertFalse(AnalysisResult.objects.filter(review=review).exists())
        self.assertEqual(
            get_analytics_data(Review.objects.filter(hotel=hotel))["summary"][
                "analyzed_reviews"
            ],
            0,
        )
        self.assertTrue(process_next_job(predictor, lease_seconds=300, max_attempts=3))
        result = AnalysisResult.objects.get(review=review)
        self.assertEqual(result.review_version, edited.version)
        self.assertEqual(result.model_version, "indobert-m23")
        self.assertEqual(
            AspectSentiment.objects.filter(result=result).count(), len(Aspect)
        )
        self.assertEqual(
            get_analytics_data(Review.objects.filter(hotel=hotel))["summary"][
                "analyzed_reviews"
            ],
            1,
        )
