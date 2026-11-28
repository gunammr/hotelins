"""Kontrak serialisasi ABSA bersama untuk dataset, model dan worker."""

from enum import IntEnum, StrEnum
from typing import TypedDict


SCHEMA_VERSION = "1.0"


class Aspect(StrEnum):
    LOKASI = "Lokasi"
    KEBERSIHAN = "Kebersihan"
    PELAYANAN = "Pelayanan"
    KAMAR_FASILITAS = "Kamar & Fasilitas"
    HARGA = "Harga"
    MAKANAN_MINUMAN = "Makanan & Minuman"
    FASILITAS_PENDUKUNG = "Fasilitas Pendukung"


class Polarity(IntEnum):
    POSITIF = 0
    NEGATIF = 1
    NETRAL = 2
    TIDAK_DISEBUT = 3


class AspectResult(TypedDict):
    aspect: str
    polarity: str


class Prediction(TypedDict):
    schema_version: str
    model_version: str
    aspects: list[AspectResult]


class PredictionError(ValueError):
    """Payload prediksi tidak sesuai kontrak."""


def validate_prediction(payload: object) -> None:
    """Tolak payload yang tidak dapat disimpan sebagai tujuh hasil kanonik."""
    if not isinstance(payload, dict) or set(payload) != {
        "schema_version",
        "model_version",
        "aspects",
    }:
        raise PredictionError("Field prediksi tidak sesuai schema.")
    if payload["schema_version"] != SCHEMA_VERSION:
        raise PredictionError("schema_version tidak didukung.")
    version = payload["model_version"]
    if not isinstance(version, str) or not version.strip():
        raise PredictionError("model_version wajib diisi.")
    results = payload["aspects"]
    if not isinstance(results, list) or len(results) != len(Aspect):
        raise PredictionError("Prediksi harus memuat tujuh aspek.")
    for expected, result in zip(Aspect, results, strict=True):
        if not isinstance(result, dict) or set(result) != {"aspect", "polarity"}:
            raise PredictionError("Field hasil aspek tidak valid.")
        if result["aspect"] != expected.name:
            raise PredictionError(f"Aspek pada posisi ini harus {expected.name}.")
        polarity = result["polarity"]
        if not isinstance(polarity, str) or polarity not in Polarity.__members__:
            raise PredictionError("Kode polaritas tidak valid.")
