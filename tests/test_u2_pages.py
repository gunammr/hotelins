"""Admin page access and wiring for U2 review and import flows."""

import uuid

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.hotels.models import Hotel
from apps.reviews.models import Review
from apps.reviews.services import create_review


class AdminPagesTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.staff = user_model.objects.create_user(
            username="u2-staff", password="test-password", is_staff=True
        )
        self.nonstaff = user_model.objects.create_user(
            username="u2-guest", password="test-password"
        )
        self.hotel = Hotel.objects.create(name="Hotel U2")
        self.review = create_review(
            {"rating": 4, "text": "Kamar nyaman dan pelayanan ramah sekali."},
            idempotency_key=uuid.uuid4(),
            source_type=Review.SourceType.WEB,
        ).review
        self.urls = (
            reverse("analytics:admin_review_list"),
            reverse(
                "analytics:admin_review_detail", kwargs={"review_id": self.review.pk}
            ),
            reverse("analytics:admin_imports"),
        )

    def test_admin_pages_require_active_staff(self):
        for url in self.urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.nonstaff)
        for url in self.urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 302)

    def test_staff_can_open_review_and_import_pages(self):
        self.client.force_login(self.staff)
        for url in self.urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        detail = self.client.get(self.urls[1])
        self.assertContains(detail, "Simpan perubahan")
        self.assertContains(detail, "Ulang analisis")
        self.assertContains(detail, "js/admin-reviews.js")
        imports = self.client.get(self.urls[2])
        self.assertContains(imports, str(self.hotel.pk))
        self.assertContains(imports, "js/admin-imports.js")
        self.assertContains(imports, "Lihat preview")

    def test_unknown_review_detail_is_404(self):
        self.client.force_login(self.staff)
        url = reverse(
            "analytics:admin_review_detail", kwargs={"review_id": uuid.uuid4()}
        )
        self.assertEqual(self.client.get(url).status_code, 404)
