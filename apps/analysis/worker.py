
import logging
import os
import time

from ml.inference import ModelLoadError, Predictor, load_predictor

logger = logging.getLogger(__name__)


def get_model_dir() -> str:
    return os.environ.get("MODEL_DIR", "artifacts/models")


def load_worker_predictor() -> Predictor:
    """Memuat predictor dari bundle model yang tersedia."""
    return load_predictor(get_model_dir())


def run_worker() -> None:
    """Menunggu bundle model tersedia sebelum worker dinyatakan siap."""
    backoff = 2
    max_backoff = 30

    logger.info("ABSA worker starting.")

    while True:
        try:
            predictor = load_worker_predictor()
            logger.info("ABSA worker ready. Model loaded successfully.")
            break

        except ModelLoadError as exc:
            logger.warning(
                "Worker not ready: %s - %s",
                exc.code,
                exc,
            )

        except Exception:
            logger.exception("Unexpected error while loading model.")

        time.sleep(backoff)
        backoff = min(backoff * 2, max_backoff)

    # Tahap ini masih skeleton Sprint 0.
    # Job claiming dan inference akan ditambahkan pada implementasi I1.
    while True:
        time.sleep(2)
