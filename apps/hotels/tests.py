import uuid
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.hotels.assets import HOTEL_IMAGE_ASSET_SOURCES
from apps.hotels.models import Hotel, HotelImage, RoomType


class HotelModelTests(TestCase):
    def test_singleton_constraint_allows_only_key_one(self):
        hotel = Hotel(name="Hotel")
        hotel.singleton_key = 2

        with self.assertRaises(ValidationError):
            hotel.full_clean()

    def test_database_rejects_a_second_hotel(self):
        Hotel.objects.create(name="Hotel pertama")

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Hotel.objects.create(name="Hotel kedua")

    def test_room_type_name_is_unique_per_hotel(self):
        hotel = Hotel.objects.create(name="Hotel")
        RoomType.objects.create(hotel=hotel, name="Kamar standar")
        duplicate = RoomType(hotel=hotel, name="Kamar standar")

        with self.assertRaises(ValidationError):
            duplicate.full_clean()

    def test_room_amenities_must_be_a_list_of_nonempty_strings(self):
        hotel = Hotel.objects.create(name="Hotel")
        room_type = RoomType(
            hotel=hotel,
            name="Kamar standar",
            amenities=["wifi", 1],
        )

        with self.assertRaises(ValidationError) as error:
            room_type.full_clean()

        self.assertIn("amenities", error.exception.message_dict)

    def test_hotel_image_rejects_unlisted_asset_keys(self):
        hotel = Hotel.objects.create(name="Hotel")
        image = HotelImage(
            hotel=hotel,
            asset_key="images/not-reviewed.jpg",
            alt_text="Contoh",
        )

        with self.assertRaises(ValidationError) as error:
            image.full_clean()

        self.assertIn("asset_key", error.exception.message_dict)

    def test_hotel_image_accepts_asset_with_recorded_source(self):
        hotel = Hotel.objects.create(name="Hotel")
        image = HotelImage(
            hotel=hotel,
            asset_key="hotel/gallery/lobby.jpg",
            alt_text="Lobi hotel",
        )

        with patch.dict(
            HOTEL_IMAGE_ASSET_SOURCES,
            {"hotel/gallery/lobby.jpg": "Fixture asset source"},
        ):
            image.full_clean()

    def test_hotel_image_rejects_asset_without_recorded_source(self):
        hotel = Hotel.objects.create(name="Hotel")
        image = HotelImage(
            hotel=hotel,
            asset_key="hotel/gallery/lobby.jpg",
            alt_text="Lobi hotel",
        )

        with patch.dict(
            HOTEL_IMAGE_ASSET_SOURCES,
            {"hotel/gallery/lobby.jpg": " "},
        ):
            with self.assertRaises(ValidationError) as error:
                image.full_clean()

        self.assertIn("asset_key", error.exception.message_dict)

    def test_hotel_image_room_type_must_belong_to_same_hotel(self):
        hotel = Hotel(id=uuid.uuid4(), name="Hotel pertama")
        other_hotel = Hotel(id=uuid.uuid4(), name="Hotel kedua")
        room_type = RoomType(
            id=uuid.uuid4(),
            hotel=other_hotel,
            name="Kamar standar",
        )
        image = HotelImage(
            hotel=hotel,
            room_type=room_type,
            asset_key="unlisted",
            alt_text="Contoh",
        )

        with self.assertRaises(ValidationError) as error:
            image.clean()

        self.assertIn("room_type", error.exception.message_dict)


class SeedHotelCommandTests(TestCase):
    def test_seed_is_idempotent_and_marks_placeholder_as_demo(self):
        call_command("seed_hotel")
        first = Hotel.objects.get()

        call_command("seed_hotel")
        second = Hotel.objects.get()

        self.assertEqual(Hotel.objects.count(), 1)
        self.assertEqual(first.pk, second.pk)
        self.assertIn("DEMO", second.name)
        self.assertIn("DEMO", second.description)

    def test_seed_does_not_overwrite_existing_hotel(self):
        hotel = Hotel.objects.create(
            name="Hotel terverifikasi",
            tagline="Konten operasional",
        )

        call_command("seed_hotel")
        hotel.refresh_from_db()

        self.assertEqual(Hotel.objects.count(), 1)
        self.assertEqual(hotel.name, "Hotel terverifikasi")
        self.assertEqual(hotel.tagline, "Konten operasional")
