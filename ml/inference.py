"""Loader offline untuk bundle joblib tepercaya dari tim HOTELINS."""

import hashlib
import io
import json
from importlib.metadata import PackageNotFoundError, version

from pathlib import Path
from typing import Protocol

from ml.schema import SCHEMA_VERSION, Aspect, Polarity, Prediction, PredictionError


class Predictor(Protocol):
    def predict(self, texts: list[str]) -> list[Prediction]:
        """Kembalikan satu prediksi per teks sesuai urutan input."""
        ...


class ModelLoadError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def format_predictions(labels, model_version):
    return [
        {
            "schema_version": SCHEMA_VERSION,
            "model_version": model_version,
            "aspects": [
                {"aspect": aspect.name, "polarity": Polarity(label).name}
                for aspect, label in zip(Aspect, row, strict=True)
            ],
        }
        for row in labels
    ]


class BaselinePredictor:
    def __init__(self, vectorizer, heads, model_version):
        self.vectorizer = vectorizer
        self.heads = heads
        self.model_version = model_version

    def predict(self, texts: list[str]) -> list[Prediction]:
        if not texts:
            return []
        if any(not isinstance(t, str) or not t.strip() or len(t) > 5000 for t in texts):
            raise PredictionError("Teks kosong atau di luar batas input.")
        try:
            features = self.vectorizer.transform(texts)
            columns = [head.predict(features) for head in self.heads]
            return format_predictions(zip(*columns, strict=True), self.model_version)
        except Exception as exc:
            raise PredictionError("Prediksi baseline gagal.") from exc


def load_predictor(model_dir: str) -> Predictor:
    directory = Path(model_dir)
    manifest_path = directory / "manifest.json"
    if (directory / "experiment.json").is_file() and not manifest_path.is_file():
        try:
            from ml.indobert_predictor import IndoBertPredictor

            return IndoBertPredictor(directory)
        except ImportError as exc:
            raise ModelLoadError(
                "dependency_missing", "Dependensi inference IndoBERT belum tersedia."
            ) from exc
        except (OSError, ValueError, KeyError, RuntimeError, TypeError) as exc:
            raise ModelLoadError(
                "model_invalid", "Bundle IndoBERT gagal dimuat."
            ) from exc
    if not manifest_path.is_file():
        raise ModelLoadError("model_missing", "Manifest bundle model belum tersedia.")
    try:
        manifest = json.loads(manifest_path.read_bytes())
        model_version = manifest["model_version"]
        if (
            manifest["schema_version"] != SCHEMA_VERSION
            or manifest["backend"] != "tfidf-logistic-regression"
            or not isinstance(model_version, str)
            or not model_version.strip()
            or manifest["aspect_order"] != [a.name for a in Aspect]
            or manifest["polarity_ids"] != {p.name: p.value for p in Polarity}
        ):
            raise ValueError("Kontrak bundle tidak sesuai.")
        payload = (directory / "baseline.joblib").read_bytes()
        if (
            hashlib.sha256(payload).hexdigest()
            != manifest["checksums"]["baseline.joblib"]
        ):
            raise ValueError("Checksum model tidak cocok.")
        for package in ("scikit-learn", "numpy", "scipy", "joblib", "Sastrawi"):
            if version(package) != manifest["versions"][package]:
                raise ModelLoadError("dependency_mismatch", f"Periksa versi {package}.")
        import joblib

        vectorizer, heads = joblib.load(io.BytesIO(payload))
        if (
            len(heads) != len(Aspect)
            or vectorizer.preprocessor.__name__ != manifest["preprocessing"]
        ):
            raise ValueError("Isi bundle tidak sesuai manifest.")
        for head in heads:
            if head.n_features_in_ != len(vectorizer.vocabulary_):
                raise ValueError("Dimensi classifier berbeda dari vectorizer.")
            for label in head.classes_:
                Polarity(label)
        return BaselinePredictor(vectorizer, heads, model_version)
    except ModelLoadError:
        raise
    except (PackageNotFoundError, ImportError) as exc:
        raise ModelLoadError(
            "dependency_missing", "Dependensi baseline belum tersedia."
        ) from exc
    except Exception as exc:
        raise ModelLoadError(
            "model_invalid", "Bundle baseline rusak atau tidak kompatibel."
        ) from exc
