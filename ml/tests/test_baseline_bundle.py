import hashlib
import json
import tempfile
import unittest
from importlib.metadata import version
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from ml.inference import ModelLoadError, load_predictor
from ml.preprocessing import baseline_text
from ml.schema import SCHEMA_VERSION, Aspect, Polarity, validate_prediction


class BundleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        vectorizer = TfidfVectorizer(preprocessor=baseline_text)
        matrix = vectorizer.fit_transform(["bersih", "kotor"])
        heads = [
            LogisticRegression().fit(matrix, [i % 4, (i + 1) % 4])
            for i in range(len(Aspect))
        ]
        self.payload = self.directory / "baseline.joblib"
        joblib.dump((vectorizer, heads), self.payload)
        self.manifest = {
            "model_version": "fixture-v1",
            "schema_version": SCHEMA_VERSION,
            "backend": "tfidf-logistic-regression",
            "aspect_order": [a.name for a in Aspect],
            "polarity_ids": {p.name: p.value for p in Polarity},
            "checksums": {
                "baseline.joblib": hashlib.sha256(self.payload.read_bytes()).hexdigest()
            },
            "versions": {
                pkg: version(pkg)
                for pkg in ("scikit-learn", "numpy", "scipy", "joblib")
            },
            "preprocessing": "baseline_text",
        }
        self.manifest["versions"]["Sastrawi"] = "1.0.1"

    def load(self):
        (self.directory / "manifest.json").write_text(json.dumps(self.manifest))
        return load_predictor(str(self.directory))

    def test_predictions_preserve_input_and_aspect_order(self):
        results = self.load().predict(["bersih", "kotor"])
        for offset, result in zip((0, 1), results, strict=True):
            validate_prediction(result)
            self.assertEqual(result["model_version"], "fixture-v1")
            self.assertEqual(
                result["aspects"],
                [
                    {"aspect": aspect.name, "polarity": Polarity((i + offset) % 4).name}
                    for i, aspect in enumerate(Aspect)
                ],
            )

    def test_corrupted_payload(self):
        self.payload.write_bytes(self.payload.read_bytes() + b"changed")
        with self.assertRaises(ModelLoadError) as error:
            self.load()
        self.assertEqual(error.exception.code, "model_invalid")

    def test_dependency_mismatch(self):
        self.manifest["versions"]["numpy"] = "0.0.0"
        with self.assertRaises(ModelLoadError) as error:
            self.load()
        self.assertEqual(error.exception.code, "dependency_mismatch")
