"""Interface Sprint 0 untuk adapter bundle lokal."""

from pathlib import Path
from typing import Protocol

from ml.schema import Prediction


class Predictor(Protocol):
    def predict(self, texts: list[str]) -> list[Prediction]:
        """Kembalikan satu prediksi per teks sesuai urutan input."""
        ...


class ModelLoadError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def load_predictor(model_dir: str) -> Predictor:
    """Laporkan kesiapan bundle sampai adapter model tersedia pada M1.4."""
    if not (Path(model_dir) / "manifest.json").is_file():
        raise ModelLoadError("model_missing", "Manifest bundle model belum tersedia.")
    raise ModelLoadError("adapter_unavailable", "Adapter bundle belum tersedia.")
