import json
import logging
import os
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from django.db import DatabaseError, OperationalError
from django.utils import timezone
from ml.inference import ModelLoadError, Predictor, load_predictor
from ml.schema import PredictionError, validate_prediction

from apps.analysis.jobs import (
    JobClaim,
    claim_next_job,
    complete_job,
    fail_job,
    worker_setting,
)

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


def process_next_job(
    predictor: Predictor,
    *,
    lease_seconds: int,
    max_attempts: int,
) -> bool:
    claim = claim_next_job(
        lease_seconds=lease_seconds,
        max_attempts=max_attempts,
    )
    if claim is None:
        return False
    _process_claimed_job(
        predictor,
        claim,
        max_attempts=max_attempts,
    )
    return True


def _process_claimed_job(
    predictor: Predictor,
    claim: JobClaim,
    *,
    max_attempts: int,
) -> None:
    try:
        predictions = predictor.predict([claim.review_text])
        if not isinstance(predictions, list) or len(predictions) != 1:
            raise PredictionError("Predictor must return one result per input.")
        prediction = predictions[0]
        validate_prediction(prediction)
        if prediction["model_version"] != claim.model_version:
            raise PredictionError(
                "Prediction model_version does not match the job target."
            )
    except PredictionError:
        failed = fail_job(
            claim,
            error_code="invalid_prediction",
            retryable=False,
            max_attempts=max_attempts,
        )
        if failed:
            logger.error("Rejected invalid prediction for job_id=%s.", claim.job_id)
        return
    except Exception as exc:
        failed = fail_job(
            claim,
            error_code="prediction_failed",
            retryable=True,
            max_attempts=max_attempts,
        )
        if failed:
            logger.warning(
                "Prediction failed for job_id=%s; exception_type=%s.",
                claim.job_id,
                type(exc).__name__,
            )
        return

    completed = complete_job(claim, prediction)
    if completed:
        logger.info("Completed analysis job_id=%s.", claim.job_id)
    else:
        logger.info("Discarded stale analysis result for job_id=%s.", claim.job_id)


def run_worker() -> None:
    """Memuat model sekali, lalu memproses job hingga proses dihentikan."""
    poll_seconds = worker_setting("ABSA_POLL_SECONDS", 2)
    lease_seconds = worker_setting("ABSA_LEASE_SECONDS", 300)
    max_attempts = worker_setting("ABSA_MAX_ATTEMPTS", 3)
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
            predictor = _predictor
            logger.info("ABSA worker ready. Model loaded successfully.")
            write_worker_status(model_loaded=True)
            break

        time.sleep(backoff)
        backoff = min(backoff * 2, max_backoff)

    while True:
        try:
            processed = process_next_job(
                predictor,
                lease_seconds=lease_seconds,
                max_attempts=max_attempts,
            )
        except OperationalError:
            logger.exception("Retryable database operation failed in ABSA worker.")
            write_worker_status(
                model_loaded=True,
                error_code="database_unavailable",
            )
            time.sleep(poll_seconds)
            continue
        except DatabaseError:
            logger.exception("Non-retryable database error in ABSA worker; stopping.")
            write_worker_status(
                model_loaded=True,
                error_code="database_error",
            )
            raise

        write_worker_status(model_loaded=True)
        if not processed:
            time.sleep(poll_seconds)
