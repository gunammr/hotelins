"""U1 / U3.1 (A4): halaman publik filter/submit UI dan dashboard DEMO charts."""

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
        self.assertNotContains(hotel_response, "Data DEMO")
        self.assertNotContains(hotel_response, "DEMO ·")
        self.assertEqual(rooms_response.status_code, 200)
        self.assertContains(rooms_response, "Jenis Kamar")
        self.assertContains(rooms_response, "Standard Room")
        self.assertNotContains(rooms_response, "DEMO —")


class DashboardDemoChartsTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(
            username="dashboard-u3",
            password="secure-test-password",
            is_staff=True,
        )

    def test_dashboard_includes_chart_js_fixture_hooks(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("analytics:dashboard_home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, static("js/charts.js"))
        self.assertContains(response, static("vendor/chart.js/4.4.6/chart.umd.min.js"))
        self.assertContains(response, 'id="hi-chart-rating"')
        self.assertContains(response, 'id="hi-chart-aspects"')
        self.assertContains(response, "DEMO_SUMMARY")
        self.assertNotContains(response, "Data DEMO")
        self.assertNotContains(response, "berlabel DEMO")


class U1U3StaticAssetsTests(SimpleTestCase):
    def test_reviews_and_charts_js_resolve(self):
        for relative in ("js/reviews.js", "js/charts.js"):
            with self.subTest(asset=relative):
                found = finders.find(relative)
                self.assertIsNotNone(found)
                self.assertTrue(Path(found).is_file())
                self.assertIn(relative, static(relative))
