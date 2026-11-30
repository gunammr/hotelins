"""Staff hotel edits appear on the public property pages."""

from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.hotels.assets import HOTEL_IMAGE_ASSET_SOURCES
from apps.hotels.models import Facility, Hotel, HotelImage, RoomType


class HotelManagementTests(TestCase):
    def setUp(self):
        self.hotel = Hotel.objects.create(name="Hotel sebelum edit")
        self.staff = get_user_model().objects.create_user(
            username="hotel-staff", password="test-password", is_staff=True
        )
        self.url = reverse("hotels:dashboard_hotel")

    def test_profile_edit_appears_on_public_hotel_page(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.client.force_login(self.staff)
        response = self.client.post(
            self.url,
            {
                "intent": "save_profile",
                "name": "Hotel Sesuai Data",
                "address": "Denpasar",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.hotel.refresh_from_db()
        self.assertEqual(self.hotel.name, "Hotel Sesuai Data")
        self.assertContains(
            self.client.get(reverse("hotels:hotel")), "Hotel Sesuai Data"
        )
        self.assertContains(self.client.get(reverse("hotels:hotel")), "Denpasar")

    def test_invalid_star_level_keeps_existing_profile(self):
        self.client.force_login(self.staff)
        response = self.client.post(
            self.url,
            {"intent": "save_profile", "name": "Nama baru", "star_level": "6"},
        )
        self.assertEqual(response.status_code, 200)
        # Error bisa muncul di field "star_level" (form Django) atau "__all__" (DB constraint).
        form = response.context["profile_form"]
        has_error = "star_level" in form.errors or any(
            "star" in e or "bintang" in e.lower() or "1" in e and "5" in e
            for e in form.non_field_errors()
        )
        self.assertTrue(
            has_error, f"Tidak ada error star_level. form.errors={form.errors}"
        )
        self.hotel.refresh_from_db()
        self.assertEqual(self.hotel.name, "Hotel sebelum edit")

    def test_facility_and_room_edits_appear_on_public_pages(self):
        self.client.force_login(self.staff)
        facility = self.client.post(
            self.url,
            {
                "intent": "save_facility",
                "name": "Wi-Fi terverifikasi",
                "description": "Tersedia di lobi",
                "active": "on",
                "sort_order": "0",
            },
        )
        self.assertEqual(facility.status_code, 302)
        self.assertTrue(Facility.objects.filter(name="Wi-Fi terverifikasi").exists())

        room = self.client.post(
            self.url,
            {
                "intent": "save_room",
                "name": "Kamar Uji",
                "description": "Kamar untuk pengujian",
                "capacity": "2",
                "sort_order": "0",
                "amenities_text": "Wi-Fi\nMeja kerja",
            },
        )
        self.assertEqual(room.status_code, 302)
        self.assertEqual(
            RoomType.objects.get(name="Kamar Uji").amenities,
            ["Wi-Fi", "Meja kerja"],
        )
        self.assertContains(
            self.client.get(reverse("hotels:hotel")), "Wi-Fi terverifikasi"
        )
        self.assertContains(self.client.get(reverse("hotels:rooms")), "Kamar Uji")

    def test_facility_icon_choices_and_room_image_picker_appear_publicly(self):
        self.client.force_login(self.staff)
        dashboard = self.client.get(self.url)
        self.assertContains(dashboard, 'data-picker-value="wifi"')
        self.assertContains(dashboard, 'name="image_asset_key"')

        with patch.dict(
            HOTEL_IMAGE_ASSET_SOURCES,
            {"images/hotel/rooms/deluxe.jpg": "Foto berizin untuk fixture"},
        ):
            fac_resp = self.client.post(
                self.url,
                {
                    "intent": "save_facility",
                    "name": "Wi-Fi 100 Mbps",
                    "icon_key": "wifi",
                    "active": "on",
                    "sort_order": "0",
                },
            )
            self.assertEqual(fac_resp.status_code, 302)
            self.assertEqual(
                Facility.objects.get(name="Wi-Fi 100 Mbps").icon_key, "wifi"
            )

            room_resp = self.client.post(
                self.url,
                {
                    "intent": "save_room",
                    "name": "Kamar Bergambar",
                    "capacity": "2",
                    "sort_order": "0",
                    "image_asset_key": "images/hotel/rooms/deluxe.jpg",
                },
            )
            self.assertEqual(room_resp.status_code, 302)
            room = RoomType.objects.get(name="Kamar Bergambar")
            self.assertEqual(
                room.images.get().asset_key, "images/hotel/rooms/deluxe.jpg"
            )
            rooms_page = self.client.get(reverse("hotels:rooms"))
            self.assertContains(rooms_page, "/static/images/hotel/rooms/deluxe.jpg")

    def test_gallery_uses_only_approved_assets_and_appears_publicly(self):
        self.client.force_login(self.staff)
        with patch.dict(
            HOTEL_IMAGE_ASSET_SOURCES,
            {"images/hotel/gallery/lobby.jpg": "Foto berizin untuk fixture"},
        ):
            response = self.client.post(
                self.url,
                {
                    "intent": "save_image",
                    "asset_key": "images/hotel/gallery/lobby.jpg",
                    "alt_text": "Lobi Hotel Sesuai Data",
                    "sort_order": "0",
                },
            )
            self.assertEqual(response.status_code, 302)
            self.assertEqual(HotelImage.objects.count(), 1)
            page = self.client.get(reverse("hotels:hotel"))
            self.assertContains(page, "Lobi Hotel Sesuai Data")
            self.assertContains(page, "/static/images/hotel/gallery/lobby.jpg")

            image = HotelImage.objects.get()
            deleted = self.client.post(
                self.url,
                {
                    "intent": "delete_image",
                    "image_id": str(image.pk),
                },
            )
            self.assertEqual(deleted.status_code, 302)
            self.assertEqual(HotelImage.objects.count(), 0)

    def test_gallery_rejects_asset_outside_allowlist(self):
        self.client.force_login(self.staff)
        response = self.client.post(
            self.url,
            {
                "intent": "save_image",
                "asset_key": "hotel/gallery/unreviewed.jpg",
                "alt_text": "Foto tidak terverifikasi",
                "sort_order": "0",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(HotelImage.objects.count(), 0)
