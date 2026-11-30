"""
Management command: seed_demo
Mengisi database dengan data demo fiksi untuk HOTELINS agar tampilan publik
dan dashboard admin langsung terisi:
- Hotel (singleton_key=1): profil lengkap (atau update bila masih placeholder DEMO)
- Fasilitas: 6 entri dengan icon_key SVG
- Jenis kamar: 3 (Standard, Deluxe, Suite) lengkap dengan foto dan amenities
- Galeri hotel: foto lokal berizin jika galeri masih kosong
- Ulasan: >=50 ulasan fiksi bahasa Indonesia tersebar selama 6 bulan terakhir
- Analisis ABSA: AnalysisJob (done) + AnalysisResult + 7 AspectSentiment per ulasan

Aman dijalankan berulang (idempotent).
Ulasan hasil seed ditandai lewat source_review_id berawalan "seed-demo-" agar
nama tamu tampil normal di UI dan mudah dibersihkan dengan --force.

Penggunaan:
    python manage.py seed_demo
    python manage.py seed_demo --reviews 60
    python manage.py seed_demo --force
"""

from __future__ import annotations

import random
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.hotels.assets import HOTEL_IMAGE_ASSET_SOURCES
from apps.hotels.presentation import is_placeholder_hotel
from ml.schema import SCHEMA_VERSION, Aspect, Polarity

DEMO_SOURCE_PREFIX = "seed-demo-"

# (rating, teks_ulasan, hint_aspek_utama)
REVIEW_POOL: list[tuple[int, str, dict[Aspect, str]]] = [
    (
        5,
        "Hotel yang luar biasa! Kamar sangat bersih dan nyaman, staf sangat ramah dan profesional. Pemandangan dari kamar sangat indah, pasti akan kembali lagi!",
        {
            Aspect.KAMAR_FASILITAS: Polarity.POSITIF.name,
            Aspect.KEBERSIHAN: Polarity.POSITIF.name,
            Aspect.PELAYANAN: Polarity.POSITIF.name,
        },
    ),
    (
        4,
        "Pelayanan sangat memuaskan, lokasi strategis dan mudah dijangkau. Restoran hotelnya juga enak. Hanya saja AC di kamar sedikit berisik saat malam.",
        {
            Aspect.PELAYANAN: Polarity.POSITIF.name,
            Aspect.LOKASI: Polarity.POSITIF.name,
            Aspect.MAKANAN_MINUMAN: Polarity.POSITIF.name,
            Aspect.KAMAR_FASILITAS: Polarity.NETRAL.name,
        },
    ),
    (
        5,
        "Pengalaman menginap yang tidak terlupakan! Kolam renang sangat terawat dan bersih. Sarapan buffetnya sangat lengkap dan lezat.",
        {
            Aspect.FASILITAS_PENDUKUNG: Polarity.POSITIF.name,
            Aspect.KEBERSIHAN: Polarity.POSITIF.name,
            Aspect.MAKANAN_MINUMAN: Polarity.POSITIF.name,
        },
    ),
    (
        3,
        "Kamar cukup nyaman, tetapi proses check-in terasa agak lama saat akhir pekan. Lokasi sangat strategis dan akses ke pusat kota mudah.",
        {
            Aspect.KAMAR_FASILITAS: Polarity.POSITIF.name,
            Aspect.PELAYANAN: Polarity.NEGATIF.name,
            Aspect.LOKASI: Polarity.POSITIF.name,
        },
    ),
    (
        5,
        "Sangat puas dengan pelayanan tim resepsionis dan housekeeping. Kamar bersih, wangi, serta pencahayaan hangat membuat istirahat makin nyaman.",
        {
            Aspect.PELAYANAN: Polarity.POSITIF.name,
            Aspect.KEBERSIHAN: Polarity.POSITIF.name,
            Aspect.KAMAR_FASILITAS: Polarity.POSITIF.name,
        },
    ),
    (
        2,
        "Kamar kurang bersih, ditemukan noda di karpet dan respon staf cukup lambat saat meminta handuk tambahan. Harga kurang sebanding dengan kondisi kamar.",
        {
            Aspect.KEBERSIHAN: Polarity.NEGATIF.name,
            Aspect.PELAYANAN: Polarity.NEGATIF.name,
            Aspect.HARGA: Polarity.NEGATIF.name,
        },
    ),
    (
        4,
        "Secara keseluruhan sangat memuaskan. Sarapan bervariasi dan rasanya enak, kolam renang bersih. Hanya area parkir terasa agak jauh dari lobi utama.",
        {
            Aspect.MAKANAN_MINUMAN: Polarity.POSITIF.name,
            Aspect.KEBERSIHAN: Polarity.POSITIF.name,
            Aspect.FASILITAS_PENDUKUNG: Polarity.NETRAL.name,
        },
    ),
    (
        1,
        "Sangat kecewa dengan kondisi kamar mandi yang kurang terawat dan AC yang tidak dingin. Penanganan keluhan dari resepsionis juga butuh waktu lama.",
        {
            Aspect.KEBERSIHAN: Polarity.NEGATIF.name,
            Aspect.KAMAR_FASILITAS: Polarity.NEGATIF.name,
            Aspect.PELAYANAN: Polarity.NEGATIF.name,
        },
    ),
    (
        5,
        "Tempat yang sempurna untuk berlibur! Suite room sangat luas dan mewah, layanan staf ramah serta perhatian pada setiap detail.",
        {
            Aspect.KAMAR_FASILITAS: Polarity.POSITIF.name,
            Aspect.PELAYANAN: Polarity.POSITIF.name,
        },
    ),
    (
        4,
        "Hotel dengan fasilitas lengkap dan terawat. Lokasi dekat pusat perbelanjaan dan kuliner. Harga masih masuk akal untuk kenyamanan yang didapat.",
        {
            Aspect.FASILITAS_PENDUKUNG: Polarity.POSITIF.name,
            Aspect.LOKASI: Polarity.POSITIF.name,
            Aspect.HARGA: Polarity.POSITIF.name,
        },
    ),
    (
        3,
        "Kualitas kamar standar dan bersih, tetapi pilihan menu restoran terasa terbatas dan Wi-Fi sempat melambat di malam hari.",
        {
            Aspect.KEBERSIHAN: Polarity.POSITIF.name,
            Aspect.MAKANAN_MINUMAN: Polarity.NETRAL.name,
            Aspect.FASILITAS_PENDUKUNG: Polarity.NEGATIF.name,
        },
    ),
    (
        5,
        "Pelayanan konsisten dari tahun ke tahun. Sarapan lezat, kasur sangat nyaman, kebersihan terjaga, dan lokasi dekat dari berbagai tujuan wisata.",
        {
            Aspect.PELAYANAN: Polarity.POSITIF.name,
            Aspect.MAKANAN_MINUMAN: Polarity.POSITIF.name,
            Aspect.KAMAR_FASILITAS: Polarity.POSITIF.name,
            Aspect.LOKASI: Polarity.POSITIF.name,
        },
    ),
    (
        2,
        "Air panas di kamar mandi tidak stabil di pagi hari dan suara dari koridor cukup terdengar. Staf ramah namun perbaikan fasilitas terasa lambat.",
        {
            Aspect.KAMAR_FASILITAS: Polarity.NEGATIF.name,
            Aspect.PELAYANAN: Polarity.NETRAL.name,
        },
    ),
    (
        4,
        "Proses check-in cepat dan efisien. Kamar bersih dan rapi, sarapan paginya punya menu tradisional yang lezat serta kopi yang nikmat.",
        {
            Aspect.PELAYANAN: Polarity.POSITIF.name,
            Aspect.KEBERSIHAN: Polarity.POSITIF.name,
            Aspect.MAKANAN_MINUMAN: Polarity.POSITIF.name,
        },
    ),
    (
        5,
        "Harga sepadan dengan kualitas bintang lima yang diberikan. Kolam renang, restoran, hingga area parkir tertata rapi dan aman.",
        {
            Aspect.HARGA: Polarity.POSITIF.name,
            Aspect.FASILITAS_PENDUKUNG: Polarity.POSITIF.name,
            Aspect.MAKANAN_MINUMAN: Polarity.POSITIF.name,
        },
    ),
    (
        3,
        "Lokasi strategis memudahkan mobilitas selama dinas. Kamar cukup bersih meski ukurannya tidak terlalu besar untuk dua koper besar.",
        {
            Aspect.LOKASI: Polarity.POSITIF.name,
            Aspect.KEBERSIHAN: Polarity.POSITIF.name,
            Aspect.KAMAR_FASILITAS: Polarity.NETRAL.name,
        },
    ),
    (
        1,
        "Kualitas sarapan jauh dari harapan dan meja restoran lama dibersihkan saat jam sibuk. Tarif kamar juga terasa terlalu mahal untuk pengalaman seperti ini.",
        {
            Aspect.MAKANAN_MINUMAN: Polarity.NEGATIF.name,
            Aspect.KEBERSIHAN: Polarity.NEGATIF.name,
            Aspect.HARGA: Polarity.NEGATIF.name,
        },
    ),
    (
        4,
        "Liburan keluarga jadi menyenangkan. Kolam renang aman untuk anak, staf sangat membantu, dan suasana lobi tenang serta nyaman.",
        {
            Aspect.FASILITAS_PENDUKUNG: Polarity.POSITIF.name,
            Aspect.PELAYANAN: Polarity.POSITIF.name,
        },
    ),
]

GUEST_NAMES = [
    "Anisa Rahayu",
    "Budi Santoso",
    "Citra Dewi",
    "Dicky Prasetyo",
    "Eka Sari",
    "Fahmi Hidayat",
    "Gita Nuraini",
    "Hendra Kurniawan",
    "Indah Permata",
    "Joko Wijaya",
    "Kartika Sari",
    "Lina Marlina",
    "Mira Susanti",
    "Nugroho Prabowo",
    "Olivia Putri",
    "Panji Setiawan",
    "Qonita Zahra",
    "Rizky Firmansyah",
    "Siti Rahmawati",
    "Teguh Santoso",
    "Umi Kalsum",
    "Vira Yunita",
    "Wahyu Hidayat",
    "Xenia Pratiwi",
    "Yoga Permana",
    "Zahra Aulia",
    "Agus Supriyanto",
    "Bella Anggraini",
    "Chandra Gunawan",
    "Diana Puspita",
    "Eko Purnomo",
    "Fitria Sari",
    "Gunawan Wicaksono",
    "Hana Latifah",
    "Ivan Kristianto",
    "Juliani Hasanah",
    "Kevin Pradana",
    "Laila Khairunnisa",
    "Maulana Yusuf",
    "Nina Rachmawati",
    "Oscar Putranto",
    "Puji Lestari",
    "Rahmat Hidayat",
    "Shinta Anggraeni",
    "Taufik Ismail",
    "Uswatun Khasanah",
    "Vino Gunawan",
    "Wendi Saputra",
    "Yolanda Permata",
    "Zulkifli Anwar",
    "Ahmad Fauzi",
    "Bunga Ramadhani",
    "Cahyo Purnama",
    "Dwi Astuti",
    "Erwin Pranata",
]


def _build_aspects_for_review(
    rating: int,
    hints: dict[Aspect, str],
    rng: random.Random,
) -> dict[str, str]:
    """Kembalikan 7 aspek kanonik (nama Enum) dengan polaritas konsisten."""
    result: dict[str, str] = {}
    for aspect in Aspect:
        if aspect in hints:
            result[aspect.name] = hints[aspect]
        elif rng.random() < 0.25:
            if rating >= 4:
                result[aspect.name] = Polarity.POSITIF.name
            elif rating == 3:
                result[aspect.name] = Polarity.NETRAL.name
            else:
                result[aspect.name] = Polarity.NEGATIF.name
        else:
            result[aspect.name] = Polarity.TIDAK_DISEBUT.name
    return result


class Command(BaseCommand):
    help = (
        "Seed database dengan data demo fiksi HOTELINS: profil hotel, fasilitas, "
        "kamar, galeri, dan >=50 ulasan bahasa Indonesia beserta hasil analisisnya."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Hapus ulasan hasil seed_demo sebelumnya sebelum mengisi ulang.",
        )
        parser.add_argument(
            "--reviews",
            type=int,
            default=55,
            help="Jumlah ulasan demo yang dibuat (minimal 50, default 55).",
        )

    def handle(self, *args, **options):
        try:
            from apps.analysis.models import (
                AnalysisJob,
                AnalysisResult,
                AspectSentiment,
            )
            from apps.hotels.models import Facility, Hotel, HotelImage, RoomType
            from apps.reviews.models import Review
        except ImportError as exc:
            raise CommandError(f"Import model gagal: {exc}") from exc

        force = options["force"]
        target_count = max(50, options["reviews"])

        with transaction.atomic():
            hotel = self._seed_hotel(Hotel)
            self._seed_facilities(hotel, Facility)
            self._seed_rooms_and_gallery(hotel, RoomType, HotelImage)
            created_reviews = self._seed_reviews(
                hotel=hotel,
                Review=Review,
                AnalysisJob=AnalysisJob,
                AnalysisResult=AnalysisResult,
                AspectSentiment=AspectSentiment,
                target=target_count,
                force=force,
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed selesai. Hotel: {hotel.name} | "
                f"Fasilitas: {Facility.objects.filter(hotel=hotel).count()} | "
                f"Kamar: {RoomType.objects.filter(hotel=hotel).count()} | "
                f"Galeri: {HotelImage.objects.filter(hotel=hotel).count()} | "
                f"Total ulasan: {Review.objects.filter(hotel=hotel).count()} "
                f"(baru: {created_reviews})"
            )
        )

    def _seed_hotel(self, Hotel):
        defaults = {
            "name": "HOTELINS Bali",
            "tagline": "Pengalaman Menginap yang Nyaman dan Berkesan",
            "description": (
                "HOTELINS hadir sebagai destinasi menginap premium yang memadukan "
                "keanggunan arsitektur modern dengan keramahan khas Indonesia. "
                "Setiap detail kamar dan fasilitas dirancang untuk memberikan "
                "kenyamanan maksimal bagi tamu bisnis maupun keluarga."
            ),
            "address": "Jl. Kayu Aya No. 88, Seminyak, Badung, Bali 80361",
            "contact_phone": "+62 361 555 8888",
            "contact_email": "reservasi@hotelins.id",
            "star_level": 5,
            "established_year": 2010,
            "total_rooms": 120,
        }
        hotel, created = Hotel.objects.get_or_create(
            singleton_key=1,
            defaults=defaults,
        )
        if not created and is_placeholder_hotel(hotel):
            for field, value in defaults.items():
                setattr(hotel, field, value)
            hotel.save()
            self.stdout.write(f"Hotel placeholder diperbarui: {hotel.name}")
        else:
            status = "Dibuat baru" if created else "Sudah terkonfigurasi, dipertahankan"
            self.stdout.write(f"Hotel: {hotel.name} ({status})")
        return hotel

    def _seed_facilities(self, hotel, Facility):
        facilities_data = [
            (
                "Wi-Fi Gratis",
                "wifi",
                "Koneksi internet berkecepatan tinggi di kamar, lobi, dan restoran.",
                1,
            ),
            (
                "Kolam Renang",
                "pool",
                "Kolam renang outdoor dengan area bersantai yang nyaman dan bersih.",
                2,
            ),
            (
                "Restoran & Sarapan",
                "restaurant",
                "Menyajikan hidangan lokal dan internasional serta sarapan harian.",
                3,
            ),
            (
                "Area Parkir",
                "parking",
                "Area parkir luas dengan pengawasan keamanan 24 jam.",
                4,
            ),
            (
                "AC Sentral",
                "ac",
                "Pendingin udara modern dengan pengaturan suhu individual di kamar.",
                5,
            ),
            (
                "Resepsionis 24 Jam",
                "reception",
                "Tim layanan tamu siap membantu kebutuhan check-in dan informasi kapan saja.",
                6,
            ),
        ]
        for name, icon_key, desc, sort_order in facilities_data:
            obj, created = Facility.objects.get_or_create(
                hotel=hotel,
                name=name,
                defaults={
                    "icon_key": icon_key,
                    "description": desc,
                    "active": True,
                    "sort_order": sort_order,
                },
            )
            if not created and not obj.icon_key:
                obj.icon_key = icon_key
                obj.description = obj.description or desc
                obj.save(update_fields=["icon_key", "description"])

    def _seed_rooms_and_gallery(self, hotel, RoomType, HotelImage):
        rooms_data = [
            {
                "name": "Standard Room",
                "capacity": 2,
                "area_m2": 28,
                "bed_info": "King Bed atau Twin Bed",
                "floor_info": "Lantai 3–8",
                "description": (
                    "Kamar modern minimalis yang nyaman dan fungsional, ideal untuk "
                    "perjalanan bisnis maupun liburan singkat."
                ),
                "amenities": [
                    "King / Twin Bed",
                    'Smart TV LED 42"',
                    "Wi-Fi 100 Mbps",
                    "Mini Bar & Pembuat Kopi",
                    "Safe Deposit Box",
                    "AC Individual",
                ],
                "sort_order": 1,
                "image_key": "images/hotel/rooms/standard.jpg",
            },
            {
                "name": "Deluxe Room",
                "capacity": 3,
                "area_m2": 40,
                "bed_info": "Super King Bed",
                "floor_info": "Lantai 9–15",
                "description": (
                    "Ruang lebih luas dengan pencahayaan hangat, area duduk terpisah, "
                    "dan jendela panoramik menghadap taman atau kota."
                ),
                "amenities": [
                    "Super King Bed",
                    'Smart TV LED 55"',
                    "Bathtub & Rain Shower",
                    "Ruang Duduk Santai",
                    "Mesin Kopi Kapsul",
                    "Wi-Fi 100 Mbps",
                ],
                "sort_order": 2,
                "image_key": "images/hotel/rooms/deluxe.jpg",
            },
            {
                "name": "Suite Room",
                "capacity": 4,
                "area_m2": 65,
                "bed_info": "2 Kamar Tidur + Ruang Tamu",
                "floor_info": "Lantai 16–20",
                "description": (
                    "Pengalaman menginap premium dengan ruang tamu terpisah, pantry, "
                    "serta fasilitas eksklusif untuk keluarga atau tamu VIP."
                ),
                "amenities": [
                    "2 Kamar Tidur",
                    "Living Room Terpisah",
                    "Jacuzzi & Rain Shower",
                    "Pantry & Dining Area",
                    "Layanan Butler 24 Jam",
                    "Sarapan Dalam Kamar",
                ],
                "sort_order": 3,
                "image_key": "images/hotel/rooms/suite.jpg",
            },
        ]

        for data in rooms_data:
            image_key = data.pop("image_key")
            room, _ = RoomType.objects.get_or_create(
                hotel=hotel,
                name=data["name"],
                defaults=data,
            )
            if image_key in HOTEL_IMAGE_ASSET_SOURCES and not room.images.exists():
                HotelImage.objects.create(
                    hotel=hotel,
                    room_type=room,
                    asset_key=image_key,
                    alt_text=room.name,
                    sort_order=room.sort_order,
                )

        # Pastikan galeri umum (room_type=None) punya foto jika masih kosong
        if not HotelImage.objects.filter(hotel=hotel, room_type__isnull=True).exists():
            gallery_items = [
                ("images/hotel/about/lobby.jpg", "Lobi utama hotel", 1),
                ("images/hotel/about/pool.jpg", "Area kolam renang outdoor", 2),
                ("images/hotel/about/restaurant.jpg", "Restoran dan ruang makan", 3),
                ("images/hotel/gallery/resort-pool.jpg", "Suasana taman dan kolam", 4),
                (
                    "images/hotel/gallery/exterior-night.jpg",
                    "Eksterior hotel malam hari",
                    5,
                ),
                ("images/hotel/hero/lobby-evening.jpg", "Area lounge sore hari", 6),
            ]
            for asset_key, alt_text, sort_order in gallery_items:
                if asset_key in HOTEL_IMAGE_ASSET_SOURCES:
                    HotelImage.objects.create(
                        hotel=hotel,
                        room_type=None,
                        asset_key=asset_key,
                        alt_text=alt_text,
                        sort_order=sort_order,
                    )

    def _seed_reviews(
        self,
        *,
        hotel,
        Review,
        AnalysisJob,
        AnalysisResult,
        AspectSentiment,
        target: int,
        force: bool,
    ) -> int:
        seeded_qs = Review.objects.filter(
            hotel=hotel,
            source_review_id__startswith=DEMO_SOURCE_PREFIX,
        )
        if force:
            deleted, _ = seeded_qs.delete()
            self.stdout.write(f"Menghapus {deleted} entri demo lama (--force).")

        existing_count = Review.objects.filter(
            hotel=hotel,
            source_review_id__startswith=DEMO_SOURCE_PREFIX,
        ).count()
        to_create = max(0, target - existing_count)
        if to_create == 0:
            self.stdout.write(
                f"Ulasan demo sudah tersedia ({existing_count} >= {target}), dilewati."
            )
            return 0

        now = timezone.now()
        rng = random.Random(2026)

        pool = list(REVIEW_POOL)
        while len(pool) < to_create:
            pool.extend(REVIEW_POOL)
        rng.shuffle(pool)

        names = list(GUEST_NAMES)
        while len(names) < to_create:
            names.extend(GUEST_NAMES)
        rng.shuffle(names)

        created = 0
        for idx in range(to_create):
            rating, text, hints = pool[idx]
            guest_name = names[idx]
            days_ago = rng.randint(0, 175)
            hours_ago = rng.randint(0, 23)
            reviewed_at = now - timedelta(days=days_ago, hours=hours_ago)
            source_id = f"{DEMO_SOURCE_PREFIX}{existing_count + idx + 1:04d}"

            review = Review.objects.create(
                hotel=hotel,
                guest_name=guest_name,
                rating=rating,
                review_text=text,
                source_type=Review.SourceType.IMPORT,
                source_review_id=source_id,
                reviewed_at=reviewed_at,
                version=1,
            )

            AnalysisJob.objects.create(
                review=review,
                status=AnalysisJob.Status.DONE,
                target_review_version=1,
                target_model_version=settings.MODEL_VERSION,
                available_at=reviewed_at,
            )

            analysis_result = AnalysisResult.objects.create(
                review=review,
                review_version=1,
                model_version=settings.MODEL_VERSION,
                schema_version=SCHEMA_VERSION,
                processed_at=reviewed_at,
            )

            aspect_map = _build_aspects_for_review(rating, hints, rng)
            AspectSentiment.objects.bulk_create(
                [
                    AspectSentiment(
                        result=analysis_result,
                        aspect=aspect_code,
                        polarity=polarity_code,
                    )
                    for aspect_code, polarity_code in aspect_map.items()
                ]
            )
            created += 1

        return created
