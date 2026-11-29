from datetime import timedelta
from typing import NoReturn

from django.core.management.base import BaseCommand
from django.db import DatabaseError, connection
from django.utils import timezone

from apps.analysis.worker import (
    WORKER_HEARTBEAT_TIMEOUT,
    read_worker_status,
)


class Command(BaseCommand):
    help = "Memeriksa heartbeat, status model, dan koneksi database worker."

    def handle(self, *args, **options):
        try:
            connection.ensure_connection()
        except DatabaseError:
            self._not_ready("database_unavailable")

        try:
            status = read_worker_status()
        except (OSError, ValueError):
            self._not_ready("heartbeat_invalid")

        if status is None:
            self._not_ready("heartbeat_missing")

        heartbeat_age = timezone.now() - status.heartbeat_at
        if heartbeat_age < timedelta(0) or heartbeat_age > WORKER_HEARTBEAT_TIMEOUT:
            self._not_ready("heartbeat_stale")

        if not status.model_loaded:
            self._not_ready(status.error_code or "model_not_loaded")

        self.stdout.write(self.style.SUCCESS("Worker ready."))

    def _not_ready(self, reason: str) -> NoReturn:
        self.stderr.write(self.style.ERROR(f"Worker not ready: {reason}"))
        raise SystemExit(1)
