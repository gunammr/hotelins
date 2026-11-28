
from django.core.management.base import BaseCommand

from apps.analysis.worker import run_worker


class Command(BaseCommand):
    help = "Menjalankan ABSA background worker."

    def handle(self, *args, **options):
        self.stdout.write("Starting ABSA worker...")
        run_worker()
