"""Independent metric oracle fixtures; not tests of model accuracy."""

import hashlib
import json
import unittest
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support

from ml.evaluate import evaluate_predictions, load_validation
from ml.schema import SCHEMA_VERSION, Aspect, Polarity


LABELS = tuple(int(polarity) for polarity in Polarity)


def evaluate_repeated_aspect_labels(y_true, y_pred):
    targets = [[actual] * len(Aspect) for actual in y_true]
    predictions = [
        {
            "schema_version": SCHEMA_VERSION,
            "model_version": "independent-oracle-fixture",
            "aspects": [
                {"aspect": aspect.name, "polarity": Polarity(predicted).name}
                for aspect in Aspect
            ],
        }
        for predicted in y_pred
    ]
    return evaluate_predictions(targets, predictions)


class MetricOracleTests(unittest.TestCase):
    def test_four_label_metrics_match_manual_values(self):
        y_true = [0, 0, 1, 1, 2, 2, 3, 3]
        y_pred = [0, 1, 1, 2, 2, 0, 3, 0]

        precision, recall, f1, support = precision_recall_fscore_support(
            y_true,
            y_pred,
            labels=LABELS,
            average=None,
            zero_division=0,
        )

        self.assertEqual(LABELS, (0, 1, 2, 3))
        self.assertEqual(support.tolist(), [2, 2, 2, 2])
        self.assertEqual(
            confusion_matrix(y_true, y_pred, labels=LABELS).tolist(),
            [
                [1, 1, 0, 0],
                [0, 1, 1, 0],
                [1, 0, 1, 0],
                [1, 0, 0, 1],
            ],
        )
        for actual, expected in zip(
            precision,
            (Fraction(1, 3), Fraction(1, 2), Fraction(1, 2), 1),
            strict=True,
        ):
            self.assertAlmostEqual(float(actual), float(expected))
        for actual in recall:
            self.assertAlmostEqual(float(actual), 0.5)
        for actual, expected in zip(
            f1,
            (Fraction(2, 5), Fraction(1, 2), Fraction(1, 2), Fraction(2, 3)),
            strict=True,
        ):
            self.assertAlmostEqual(float(actual), float(expected))

        self.assertAlmostEqual(
            f1_score(y_true, y_pred, labels=LABELS, average="macro", zero_division=0),
            float(Fraction(31, 60)),
        )
        self.assertAlmostEqual(sum(precision) / len(LABELS), float(Fraction(7, 12)))
        self.assertAlmostEqual(sum(recall) / len(LABELS), 0.5)

    def test_empty_source_labels_are_scored_as_not_mentioned(self):
        # M1.1 expands labels=[] to TIDAK_DISEBUT; this is its one-aspect oracle.
        y_true = [int(Polarity.TIDAK_DISEBUT)]
        y_pred = [int(Polarity.TIDAK_DISEBUT)]

        _, _, f1, support = precision_recall_fscore_support(
            y_true,
            y_pred,
            labels=LABELS,
            average=None,
            zero_division=0,
        )

        self.assertEqual(support.tolist(), [0, 0, 0, 1])
        self.assertEqual(f1.tolist(), [0.0, 0.0, 0.0, 1.0])
        self.assertAlmostEqual(
            f1_score(y_true, y_pred, labels=LABELS, average="macro", zero_division=0),
            0.25,
        )

    def test_zero_support_class_stays_in_four_label_macro(self):
        y_true = [0, 0, 1, 1, 3, 3]
        y_pred = [0, 0, 1, 1, 2, 3]

        precision, recall, f1, support = precision_recall_fscore_support(
            y_true,
            y_pred,
            labels=LABELS,
            average=None,
            zero_division=0,
        )

        self.assertEqual(support.tolist(), [2, 2, 0, 2])
        self.assertEqual(float(precision[2]), 0.0)
        self.assertEqual(float(recall[2]), 0.0)
        self.assertEqual(f1.tolist(), [1.0, 1.0, 0.0, 2 / 3])
        self.assertEqual(
            confusion_matrix(y_true, y_pred, labels=LABELS).tolist(),
            [
                [2, 0, 0, 0],
                [0, 2, 0, 0],
                [0, 0, 0, 0],
                [0, 0, 1, 1],
            ],
        )
        self.assertAlmostEqual(
            f1_score(y_true, y_pred, labels=LABELS, average="macro", zero_division=0),
            float(Fraction(2, 3)),
        )


class EvaluatorIntegrationTests(unittest.TestCase):
    def test_evaluator_matches_four_class_manual_oracle_for_seven_aspects(self):
        y_true = [0, 0, 1, 1, 2, 2, 3, 3]
        y_pred = [0, 1, 1, 2, 2, 0, 3, 0]
        expected_matrix = [
            [1, 1, 0, 0],
            [0, 1, 1, 0],
            [1, 0, 1, 0],
            [1, 0, 0, 1],
        ]
        expected_metrics = {
            "POSITIF": (2, Fraction(1, 3), Fraction(1, 2), Fraction(2, 5)),
            "NEGATIF": (2, Fraction(1, 2), Fraction(1, 2), Fraction(1, 2)),
            "NETRAL": (2, Fraction(1, 2), Fraction(1, 2), Fraction(1, 2)),
            "TIDAK_DISEBUT": (2, 1, Fraction(1, 2), Fraction(2, 3)),
        }

        report = evaluate_repeated_aspect_labels(y_true, y_pred)

        self.assertEqual(report["review_count"], 8)
        self.assertEqual(
            report["class_order"], [polarity.name for polarity in Polarity]
        )
        self.assertEqual(set(report["per_aspect"]), {aspect.name for aspect in Aspect})
        for result in report["per_aspect"].values():
            self.assertEqual(result["confusion_matrix"], expected_matrix)
            for label, (support, precision, recall, f1) in expected_metrics.items():
                with self.subTest(label=label):
                    metrics = result["per_class"][label]
                    self.assertEqual(metrics["support"], support)
                    self.assertAlmostEqual(metrics["precision"], float(precision))
                    self.assertAlmostEqual(metrics["recall"], float(recall))
                    self.assertAlmostEqual(metrics["f1"], float(f1))
                    self.assertFalse(metrics["zero_support"])
            self.assertAlmostEqual(result["macro_f1"], float(Fraction(31, 60)))
        self.assertAlmostEqual(report["mean_macro_f1"], float(Fraction(31, 60)))

    def test_evaluator_keeps_not_mentioned_and_zero_support_classes_explicit(self):
        not_mentioned = evaluate_repeated_aspect_labels([3], [3])
        for result in not_mentioned["per_aspect"].values():
            self.assertEqual(
                [result["per_class"][label.name]["support"] for label in Polarity],
                [0, 0, 0, 1],
            )
            self.assertEqual(
                [result["per_class"][label.name]["f1"] for label in Polarity],
                [0.0, 0.0, 0.0, 1.0],
            )
            self.assertAlmostEqual(result["macro_f1"], 0.25)

        zero_support = evaluate_repeated_aspect_labels(
            [0, 0, 1, 1, 3, 3], [0, 0, 1, 1, 2, 3]
        )
        for result in zero_support["per_aspect"].values():
            neutral = result["per_class"]["NETRAL"]
            self.assertEqual(neutral["support"], 0)
            self.assertTrue(neutral["zero_support"])
            self.assertEqual(neutral["f1"], 0.0)
            self.assertAlmostEqual(result["macro_f1"], float(Fraction(2, 3)))
        self.assertAlmostEqual(zero_support["mean_macro_f1"], float(Fraction(2, 3)))

    def test_validation_loader_rejects_checksum_mismatch(self):
        row = {
            "review_id": 1,
            "text": "fixture validation",
            "targets": [int(Polarity.TIDAK_DISEBUT)] * len(Aspect),
        }
        content = (json.dumps(row) + "\n").encode("utf-8")
        with TemporaryDirectory() as directory:
            root = Path(directory)
            data_dir = root / "data"
            data_dir.mkdir()
            validation_path = data_dir / "val.jsonl"
            validation_path.write_bytes(content)
            manifest_path = root / "manifest.json"
            manifest_path.write_text(
                json.dumps(
                    {
                        "manifest_version": "1.0",
                        "schema_version": SCHEMA_VERSION,
                        "aspect_order": [aspect.name for aspect in Aspect],
                        "polarity_ids": {
                            polarity.name: int(polarity) for polarity in Polarity
                        },
                        "issues": [],
                        "outputs": [
                            {
                                "split": "val",
                                "file": "val.jsonl",
                                "sha256": hashlib.sha256(content).hexdigest(),
                                "bytes": len(content),
                                "records": 1,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            self.assertEqual(load_validation(manifest_path, data_dir), [row])
            validation_path.write_bytes(content + b" ")
            with self.assertRaisesRegex(ValueError, "tidak cocok"):
                load_validation(manifest_path, data_dir)
