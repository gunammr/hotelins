
from django.core.management.base import BaseCommand

from apps.analysis.worker import load_worker_predictor


class Command(BaseCommand):
    help = "Memeriksa kesiapan model untuk ABSA worker."

    def handle(self, *args, **options):
        try:
            load_worker_predictor()
        except Exception as exc:
            self.stderr.write(
                self.style.ERROR(
                    f"Worker not ready: {getattr(exc, 'code', 'unexpected_error')} - {exc}"
                )
            )
            raise SystemExit(1)

        self.stdout.write(
            self.style.SUCCESS("Worker ready. Model loaded successfully.")
        )
