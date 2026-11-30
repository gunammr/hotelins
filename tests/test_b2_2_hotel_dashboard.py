"""B2.2 (A4): dashboard kelola hotel → perubahan tampil di halaman publik."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from unittest.mock import patch

from apps.hotels.assets import HOTEL_IMAGE_ASSET_SOURCES
from apps.hotels.models import Facility, Hotel, HotelImage, RoomType


User = get_user_model()


class HotelDashboardB22Tests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username="hotel-admin",
            password="test-pass-123",
            is_staff=True,
        )
        self.guest = User.objects.create_user(
            username="hotel-guest",
            password="test-pass-123",
            is_staff=False,
        )
        self.hotel = Hotel.objects.create(
            name="DEMO HOTEL (belum dikonfigurasi)",
            tagline="Data DEMO",
            description="Placeholder",
        )

    def test_dashboard_requires_staff(self):
        url = reverse("hotels:dashboard_hotel")
        anon = self.client.get(url)
        self.assertEqual(anon.status_code, 302)
        self.assertIn(reverse("accounts:login"), anon["Location"])

        self.client.login(username="hotel-guest", password="test-pass-123")
        denied = self.client.get(url)
        self.assertEqual(denied.status_code, 302)

        self.client.login(username="hotel-admin", password="test-pass-123")
        ok = self.client.get(url)
        self.assertEqual(ok.status_code, 200)
        self.assertContains(ok, "Informasi Hotel")
        self.assertContains(ok, "Profil hotel")
        self.assertNotContains(ok, "DEMO HOTEL")
        self.assertNotContains(ok, "Data DEMO")
        self.hotel.refresh_from_db()
        self.assertNotIn("DEMO", self.hotel.name.upper())

    def test_profile_update_appears_on_public_pages(self):
        self.client.login(username="hotel-admin", password="test-pass-123")
        response = self.client.post(
            reverse("hotels:dashboard_hotel"),
            {
                "intent": "save_profile",
                "name": "HOTELINS Ubud",
                "tagline": "Nyaman di jantung Ubud",
                "description": "Hotel butik dengan fokus layanan dan ulasan aspek.",
                "address": "Jl. Raya Ubud No. 1",
                "contact_email": "info@hotelins.test",
                "contact_phone": "+62-361-000000",
                "star_level": "4",
                "established_year": "2019",
                "total_rooms": "48",
            },
        )
        self.assertEqual(response.status_code, 302)

        hotel = Hotel.objects.get(singleton_key=1)
        self.assertEqual(hotel.name, "HOTELINS Ubud")
        self.assertEqual(hotel.star_level, 4)

        public = self.client.get(reverse("hotels:hotel"))
        self.assertContains(public, "HOTELINS Ubud")
        self.assertContains(public, "Nyaman di jantung Ubud")
        self.assertContains(public, "2019")
        self.assertContains(public, "48")

        home = self.client.get(reverse("hotels:home"))
        self.assertContains(home, "HOTELINS Ubud")

    def test_facility_and_room_appear_on_public_pages(self):
        self.client.login(username="hotel-admin", password="test-pass-123")

        self.client.post(
            reverse("hotels:dashboard_hotel"),
            {
                "intent": "save_facility",
                "name": "Kolam Infinity",
                "description": "Kolam luar ruangan",
                "icon_key": "pool",
                "active": "on",
                "sort_order": "1",
            },
        )
        self.assertTrue(
            Facility.objects.filter(hotel=self.hotel, name="Kolam Infinity").exists()
        )

        self.client.post(
            reverse("hotels:dashboard_hotel"),
            {
                "intent": "save_room",
                "name": "Deluxe Garden",
                "description": "Kamar menghadap taman",
                "capacity": "3",
                "area_m2": "32.50",
                "bed_info": "1 king",
                "floor_info": "Lantai 2",
                "amenities_text": "Wi-Fi\nBalkon",
                "sort_order": "1",
            },
        )
        room = RoomType.objects.get(hotel=self.hotel, name="Deluxe Garden")
        self.assertEqual(room.amenities, ["Wi-Fi", "Balkon"])

        home = self.client.get(reverse("hotels:home"))
        self.assertContains(home, "Kolam Infinity")
        self.assertContains(home, "Deluxe Garden")

        rooms = self.client.get(reverse("hotels:rooms"))
        self.assertContains(rooms, "Deluxe Garden")
        self.assertContains(rooms, "3 tamu")
        self.assertNotContains(rooms, "STANDARD ROOM")

    def test_gallery_rejects_unlisted_asset_and_accepts_allowlisted(self):
        self.client.login(username="hotel-admin", password="test-pass-123")

        rejected = self.client.post(
            reverse("hotels:dashboard_hotel"),
            {
                "intent": "save_image",
                "asset_key": "images/not-reviewed.jpg",
                "alt_text": "Tidak valid",
                "sort_order": "0",
            },
        )
        self.assertEqual(rejected.status_code, 200)
        self.assertEqual(HotelImage.objects.count(), 0)

        with patch.dict(
            HOTEL_IMAGE_ASSET_SOURCES,
            {"hotel/gallery/lobby.jpg": "Fixture provenance for tests"},
        ):
            accepted = self.client.post(
                reverse("hotels:dashboard_hotel"),
                {
                    "intent": "save_image",
                    "asset_key": "hotel/gallery/lobby.jpg",
                    "alt_text": "Lobi hotel",
                    "sort_order": "0",
                },
            )
            self.assertEqual(accepted.status_code, 302)
            self.assertEqual(HotelImage.objects.count(), 1)

            public = self.client.get(reverse("hotels:hotel"))
            self.assertContains(public, "hotel/gallery/lobby.jpg")
            self.assertContains(public, "Lobi hotel")

    def test_sidebar_links_hotel_from_analytics_dashboard(self):
        self.client.login(username="hotel-admin", password="test-pass-123")
        response = self.client.get(reverse("analytics:dashboard_home"))
        self.assertContains(response, reverse("hotels:dashboard_hotel"))
        self.assertContains(response, "Informasi Hotel")

    def test_edit_and_delete_facility_and_room(self):
        self.client.login(username="hotel-admin", password="test-pass-123")
        facility = Facility.objects.create(
            hotel=self.hotel,
            name="Spa",
            description="Area spa",
            active=True,
            sort_order=1,
        )
        room = RoomType.objects.create(
            hotel=self.hotel,
            name="Family Room",
            capacity=4,
            amenities=["Wi-Fi"],
            sort_order=1,
        )

        edit_facility = self.client.post(
            reverse("hotels:dashboard_hotel"),
            {
                "intent": "save_facility",
                "facility_id": str(facility.pk),
                "name": "Spa & Wellness",
                "description": "Area spa diperbarui",
                "icon_key": "spa",
                "active": "on",
                "sort_order": "2",
            },
        )
        self.assertEqual(edit_facility.status_code, 302)
        facility.refresh_from_db()
        self.assertEqual(facility.name, "Spa & Wellness")

        edit_room = self.client.post(
            reverse("hotels:dashboard_hotel"),
            {
                "intent": "save_room",
                "room_id": str(room.pk),
                "name": "Family Suite",
                "description": "Untuk keluarga",
                "capacity": "5",
                "area_m2": "40",
                "bed_info": "2 queen",
                "floor_info": "Lantai 3",
                "amenities_text": "Wi-Fi\nBathtub",
                "sort_order": "2",
            },
        )
        self.assertEqual(edit_room.status_code, 302)
        room.refresh_from_db()
        self.assertEqual(room.name, "Family Suite")
        self.assertEqual(room.amenities, ["Wi-Fi", "Bathtub"])

        rooms_page = self.client.get(reverse("hotels:rooms"))
        self.assertContains(rooms_page, "Family Suite")
        self.assertContains(rooms_page, "Bathtub")

        self.client.post(
            reverse("hotels:dashboard_hotel"),
            {"intent": "delete_facility", "facility_id": str(facility.pk)},
        )
        self.client.post(
            reverse("hotels:dashboard_hotel"),
            {"intent": "delete_room", "room_id": str(room.pk)},
        )
        self.assertFalse(Facility.objects.filter(pk=facility.pk).exists())
        self.assertFalse(RoomType.objects.filter(pk=room.pk).exists())

    def test_public_contact_uses_saved_profile_fields(self):
        self.hotel.name = "HOTELINS Ubud"
        self.hotel.address = "Jl. Monkey Forest"
        self.hotel.contact_email = "ubud@hotelins.test"
        self.hotel.contact_phone = "+62-361-111"
        self.hotel.save()

        page = self.client.get(reverse("hotels:hotel"))
        self.assertContains(page, "Jl. Monkey Forest")
        self.assertContains(page, "ubud@hotelins.test")
        self.assertContains(page, "+62-361-111")
        self.assertNotContains(page, "Jl. Sudirman No. 88")
        self.assertContains(page, "maps.google.com/maps?q=")
        self.assertContains(page, "Buka di Google Maps")
        self.assertContains(page, 'class="hi-map-frame"')
