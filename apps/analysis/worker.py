import json
import logging
import os
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from django.utils import timezone
from ml.inference import ModelLoadError, Predictor, load_predictor

logger: logging.Logger = logging.getLogger(__name__)

WORKER_STATUS_PATH: Path = Path(tempfile.gettempdir()) / "hotelins-worker-status.json"
WORKER_HEARTBEAT_TIMEOUT: timedelta = timedelta(seconds=300)


@dataclass(frozen=True)
class WorkerStatus:
    heartbeat_at: datetime
    model_loaded: bool
    error_code: str | None


def get_model_dir() -> str:
    return os.environ.get("MODEL_DIR", "artifacts/models")


def load_worker_predictor() -> Predictor:
    """Memuat predictor dari bundle model yang tersedia."""
    return load_predictor(get_model_dir())


def write_worker_status(model_loaded: bool, error_code: str | None = None) -> None:
    """Simpan heartbeat dan status model untuk pemeriksaan dalam container worker."""
    payload = {
        "heartbeat_at": timezone.now().isoformat(),
        "model_loaded": model_loaded,
        "error_code": error_code,
    }
    temporary_path = WORKER_STATUS_PATH.with_name(
        f".{WORKER_STATUS_PATH.name}.{os.getpid()}.tmp"
    )
    temporary_path.write_text(json.dumps(payload), encoding="utf-8")
    os.replace(temporary_path, WORKER_STATUS_PATH)


def read_worker_status() -> WorkerStatus | None:
    try:
        payload = json.loads(WORKER_STATUS_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None

    if not isinstance(payload, dict):
        raise ValueError("Worker status must be a JSON object.")

    heartbeat_at = payload.get("heartbeat_at")
    model_loaded = payload.get("model_loaded")
    error_code = payload.get("error_code")
    if not isinstance(heartbeat_at, str) or not isinstance(model_loaded, bool):
        raise ValueError("Worker status is missing required fields.")
    if error_code is not None and not isinstance(error_code, str):
        raise ValueError("Worker status error_code must be a string or null.")

    parsed_heartbeat = datetime.fromisoformat(heartbeat_at)
    if timezone.is_naive(parsed_heartbeat):
        raise ValueError("Worker heartbeat must include a timezone.")

    return WorkerStatus(
        heartbeat_at=parsed_heartbeat,
        model_loaded=model_loaded,
        error_code=error_code,
    )


def run_worker() -> None:
    """Menunggu bundle model tersedia sebelum worker dinyatakan siap."""
    backoff = 2
    max_backoff = 30

    logger.info("ABSA worker starting.")
    write_worker_status(model_loaded=False, error_code="model_loading")

    while True:
        try:
            _predictor = load_worker_predictor()
        except ModelLoadError as exc:
            logger.warning(
                "Worker not ready: %s - %s",
                exc.code,
                exc,
            )
            write_worker_status(model_loaded=False, error_code=exc.code)

        except Exception:
            logger.exception("Unexpected error while loading model.")
            write_worker_status(model_loaded=False, error_code="unexpected_error")

        else:
            logger.info("ABSA worker ready. Model loaded successfully.")
            write_worker_status(model_loaded=True)
            break

        time.sleep(backoff)
        backoff = min(backoff * 2, max_backoff)

    # Tahap ini masih skeleton Sprint 0.
    # Job claiming dan inference akan ditambahkan pada implementasi I1.
    while True:
        time.sleep(2)
        write_worker_status(model_loaded=True)
