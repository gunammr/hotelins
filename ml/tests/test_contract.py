import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from ml.inference import ModelLoadError, load_predictor
from ml.schema import Aspect, Polarity, PredictionError, validate_prediction


def fixture():
    codes = (
        "LOKASI",
        "KEBERSIHAN",
        "PELAYANAN",
        "KAMAR_FASILITAS",
        "HARGA",
        "MAKANAN_MINUMAN",
        "FASILITAS_PENDUKUNG",
    )
    labels = (
        "TIDAK_DISEBUT",
        "POSITIF",
        "NEGATIF",
        "POSITIF",
        "NETRAL",
        "TIDAK_DISEBUT",
        "TIDAK_DISEBUT",
    )
    return {
        "schema_version": "1.0",
        "model_version": "fixture-contract",
        "aspects": [
            {"aspect": code, "polarity": label}
            for code, label in zip(codes, labels, strict=True)
        ],
    }


class ContractTests(unittest.TestCase):
    def test_canonical_fixture(self):
        validate_prediction(fixture())
        self.assertEqual(Aspect("Kamar & Fasilitas").name, "KAMAR_FASILITAS")
        self.assertEqual(
            [Polarity(i).name for i in range(4)],
            ["POSITIF", "NEGATIF", "NETRAL", "TIDAK_DISEBUT"],
        )

    def test_reject_invalid_aspects(self):
        rows = fixture()["aspects"]
        for invalid in (
            rows[:-1],
            rows + rows[:1],
            rows[:-1] + rows[:1],
            rows[::-1],
            [dict(rows[0], polarity="ASING"), *rows[1:]],
            [dict(rows[0], aspect="ASING"), *rows[1:]],
        ):
            with self.subTest(invalid=invalid), self.assertRaises(PredictionError):
                validate_prediction(dict(fixture(), aspects=invalid))

    def test_reject_invalid_metadata(self):
        for override in ({"schema_version": "2.0"}, {"model_version": " "}):
            with self.subTest(override=override), self.assertRaises(PredictionError):
                validate_prediction(dict(fixture(), **override))

    def test_loader_readiness(self):
        with TemporaryDirectory() as directory:
            with self.assertRaises(ModelLoadError) as missing:
                load_predictor(directory)
            self.assertEqual(missing.exception.code, "model_missing")
            (Path(directory) / "manifest.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(ModelLoadError) as unavailable:
                load_predictor(directory)
            self.assertEqual(unavailable.exception.code, "adapter_unavailable")
