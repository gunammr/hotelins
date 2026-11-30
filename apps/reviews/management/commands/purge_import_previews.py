from django.core.management.base import BaseCommand

from apps.reviews.imports import purge_expired_import_previews


class Command(BaseCommand):
    help = "Hapus payload preview impor yang sudah melewati masa berlaku."

    def handle(self, *args, **options):
        deleted = purge_expired_import_previews()
        self.stdout.write(f"Payload preview kedaluwarsa dihapus: {deleted}")
