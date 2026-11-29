from django.core.management.base import BaseCommand

from apps.hotels.models import Hotel


class Command(BaseCommand):
    help = "Create an explicitly marked demo hotel if no hotel exists."

    def handle(self, *args, **options):
        hotel, created = Hotel.objects.get_or_create(
            singleton_key=1,
            defaults={
                "name": "DEMO HOTEL (belum dikonfigurasi)",
                "tagline": "Data DEMO - belum dikonfigurasi",
                "description": (
                    "Konten DEMO untuk pengembangan. Ganti dengan data hotel "
                    "terverifikasi sebelum digunakan secara operasional."
                ),
            },
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f"Created demo hotel {hotel.pk}."))
        else:
            self.stdout.write(f"Hotel {hotel.pk} already exists; no changes made.")
