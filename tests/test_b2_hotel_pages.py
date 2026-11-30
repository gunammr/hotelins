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
        self.url = reverse("analytics:manage_hotel")

    def test_profile_edit_appears_on_public_hotel_page(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.client.force_login(self.staff)
        response = self.client.post(
            self.url,
            {"action": "profile", "name": "Hotel Sesuai Data", "address": "Denpasar"},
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
            {"action": "profile", "name": "Nama baru", "star_level": "6"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bintang harus antara 1 dan 5")
        self.hotel.refresh_from_db()
        self.assertEqual(self.hotel.name, "Hotel sebelum edit")

    def test_facility_and_room_edits_appear_on_public_pages(self):
        self.client.force_login(self.staff)
        facility = self.client.post(
            self.url,
            {
                "action": "facilities",
                "facilities-TOTAL_FORMS": "1",
                "facilities-INITIAL_FORMS": "0",
                "facilities-0-name": "Wi-Fi terverifikasi",
                "facilities-0-description": "Tersedia di lobi",
                "facilities-0-active": "on",
                "facilities-0-sort_order": "0",
            },
        )
        self.assertEqual(facility.status_code, 302)
        self.assertTrue(Facility.objects.filter(name="Wi-Fi terverifikasi").exists())

        room = self.client.post(
            self.url,
            {
                "action": "rooms",
                "rooms-TOTAL_FORMS": "1",
                "rooms-INITIAL_FORMS": "0",
                "rooms-0-name": "Kamar Uji",
                "rooms-0-description": "Kamar untuk pengujian",
                "rooms-0-capacity": "2",
                "rooms-0-sort_order": "0",
                "rooms-0-amenities_text": "Wi-Fi\nMeja kerja",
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

    def test_gallery_uses_only_approved_assets_and_appears_publicly(self):
        self.client.force_login(self.staff)
        with patch.dict(
            HOTEL_IMAGE_ASSET_SOURCES,
            {"hotel/gallery/lobby.jpg": "Foto berizin untuk fixture"},
        ):
            response = self.client.post(
                self.url,
                {
                    "action": "images",
                    "images-TOTAL_FORMS": "1",
                    "images-INITIAL_FORMS": "0",
                    "images-0-asset_key": "hotel/gallery/lobby.jpg",
                    "images-0-alt_text": "Lobi Hotel Sesuai Data",
                    "images-0-sort_order": "0",
                },
            )
            self.assertEqual(response.status_code, 302)
            self.assertEqual(HotelImage.objects.count(), 1)
            page = self.client.get(reverse("hotels:hotel"))
            self.assertContains(page, "Lobi Hotel Sesuai Data")
            self.assertContains(page, "/static/images/hotel/gallery/lobby.jpg")

            image = HotelImage.objects.get()
            changed = self.client.post(
                self.url,
                {
                    "action": "images",
                    "images-TOTAL_FORMS": "2",
                    "images-INITIAL_FORMS": "1",
                    "images-0-id": str(image.pk),
                    "images-0-asset_key": "hotel/gallery/lobby.jpg",
                    "images-0-alt_text": "Lobi setelah edit",
                    "images-0-sort_order": "0",
                    "images-1-sort_order": "0",
                },
            )
            self.assertEqual(changed.status_code, 302)
            self.assertContains(
                self.client.get(reverse("hotels:hotel")), "Lobi setelah edit"
            )

            deleted = self.client.post(
                self.url,
                {
                    "action": "images",
                    "images-TOTAL_FORMS": "2",
                    "images-INITIAL_FORMS": "1",
                    "images-0-id": str(image.pk),
                    "images-0-asset_key": "hotel/gallery/lobby.jpg",
                    "images-0-alt_text": "Lobi setelah edit",
                    "images-0-sort_order": "0",
                    "images-0-DELETE": "on",
                    "images-1-sort_order": "0",
                },
            )
            self.assertEqual(deleted.status_code, 302)
            self.assertEqual(HotelImage.objects.count(), 0)

    def test_gallery_rejects_asset_outside_allowlist(self):
        self.client.force_login(self.staff)
        response = self.client.post(
            self.url,
            {
                "action": "images",
                "images-TOTAL_FORMS": "1",
                "images-INITIAL_FORMS": "0",
                "images-0-asset_key": "hotel/gallery/unreviewed.jpg",
                "images-0-alt_text": "Foto tidak terverifikasi",
                "images-0-sort_order": "0",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(HotelImage.objects.count(), 0)
