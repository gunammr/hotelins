"""U1 / U3 (A4): public pages and live analytics page wiring."""

import uuid
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from apps.hotels.models import Hotel
from apps.reviews.models import Review
from apps.reviews.services import create_review


class PublicReviewPagesTests(TestCase):
    def setUp(self):
        self.hotel = Hotel.objects.create(name="Hotel uji U1")
        create_review(
            {"rating": 5, "text": "Kamar bersih dan pelayanan ramah sekali."},
            idempotency_key=uuid.uuid4(),
            source_type=Review.SourceType.WEB,
        )

    def test_review_list_reads_db_and_supports_rating_filter(self):
        response = self.client.get(reverse("reviews:review_list"), {"rating": "5"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kamar bersih")
        self.assertContains(response, 'name="q"')
        self.assertContains(response, 'name="aspect"')
        self.assertEqual(response.context["total"], 1)
        self.assertContains(response, "1 ulasan sesuai filter")
        self.assertNotContains(response, "1.200 ulasan")

    def test_review_list_empty_filter_state(self):
        response = self.client.get(reverse("reviews:review_list"), {"rating": "1"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tidak ada ulasan untuk filter ini")

    def test_review_form_wires_api_and_reviews_js(self):
        response = self.client.get(reverse("reviews:review_create"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="hi-review-form"')
        self.assertContains(response, 'data-api-url="/api/v1/reviews/"')
        self.assertContains(response, static("js/reviews.js"))
        self.assertContains(response, 'for="id_guest_name"')
        self.assertContains(response, 'id="id_rating"')
        self.assertContains(response, 'for="id_text"')
        self.assertContains(response, "hi-star-picker")
        self.assertContains(response, "hi-review-card")

    def test_hotel_and_rooms_pages_render_preview_layout(self):
        hotel_response = self.client.get(reverse("hotels:hotel"))
        rooms_response = self.client.get(reverse("hotels:rooms"))

        self.assertEqual(hotel_response.status_code, 200)
        self.assertContains(hotel_response, "Informasi Hotel")
        self.assertContains(hotel_response, "HOTELINS")
        self.assertNotContains(hotel_response, "4,3 / 5")
        self.assertNotContains(hotel_response, "Data DEMO")
        self.assertNotContains(hotel_response, "DEMO ·")
        self.assertEqual(rooms_response.status_code, 200)
        self.assertContains(rooms_response, "Jenis Kamar")
        self.assertContains(rooms_response, "Standard Room")
        self.assertContains(rooms_response, "Deluxe Room")
        self.assertContains(rooms_response, "Suite Room")
        self.assertNotContains(rooms_response, "DEMO —")

    def test_seed_demo_command_populates_50_plus_reviews_idempotently(self):
        from django.conf import settings
        from django.core.management import call_command

        from apps.analysis.models import AnalysisResult

        call_command("seed_demo", reviews=52)
        self.assertGreaterEqual(Review.objects.count(), 52)
        self.assertGreaterEqual(
            AnalysisResult.objects.filter(model_version=settings.MODEL_VERSION).count(),
            52,
        )

        # Idempotent saat dijalankan ulang tanpa --force
        count_before = Review.objects.count()
        call_command("seed_demo", reviews=52)
        self.assertEqual(Review.objects.count(), count_before)

        home_resp = self.client.get(reverse("hotels:home"))
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, "Cerita dari Tamu Kami")

        list_resp = self.client.get(reverse("reviews:review_list"))
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, "ulasan sesuai filter")


class DashboardAnalyticsPagesTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(
            username="dashboard-u3",
            password="secure-test-password",
            is_staff=True,
        )

    def test_dashboard_uses_live_analytics_endpoints(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("analytics:dashboard_home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, static("js/charts.js"))
        self.assertContains(response, static("vendor/chart.js/4.4.6/chart.umd.min.js"))
        self.assertContains(response, 'id="hi-chart-rating"')
        self.assertContains(response, 'id="hi-chart-aspects"')
        self.assertContains(response, static("js/analytics-live.js"))
        self.assertContains(
            response, 'data-summary-url="/api/v1/admin/analytics/summary/"'
        )
        self.assertContains(
            response, 'data-aspects-url="/api/v1/admin/analytics/aspects/"'
        )
        self.assertContains(response, 'id="analytics-filters"')
        self.assertNotContains(response, "DEMO_SUMMARY")
        self.assertNotContains(response, "Data DEMO")
        self.assertNotContains(response, "berlabel DEMO")

    def test_three_analysis_pages_require_staff_and_load_real_endpoints(self):
        for name in ("sentiment", "aspects", "complaints"):
            url = reverse(f"analytics:{name}")
            with self.subTest(page=name):
                self.assertEqual(self.client.get(url).status_code, 302)
                self.client.force_login(self.user)
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, static("js/analytics-live.js"))
                self.assertContains(
                    response, 'data-summary-url="/api/v1/admin/analytics/summary/"'
                )
                self.assertContains(response, 'id="analytics-filters"')
                self.client.logout()


class U1U3StaticAssetsTests(SimpleTestCase):
    def test_reviews_and_charts_js_resolve(self):
        for relative in ("js/reviews.js", "js/charts.js", "js/analytics-live.js"):
            with self.subTest(asset=relative):
                found = finders.find(relative)
                self.assertIsNotNone(found)
                self.assertTrue(Path(found).is_file())
                self.assertIn(relative, static(relative))
