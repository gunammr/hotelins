"""Independent metric oracle fixtures; not tests of model accuracy."""

import unittest
from fractions import Fraction

from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support

from ml.schema import Polarity


LABELS = tuple(int(polarity) for polarity in Polarity)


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
