import unittest

from ml.preprocessing import ablation_text, baseline_text


class PreprocessingTests(unittest.TestCase):
    def test_baseline_normalizes_noise_and_keeps_negation_numbers_and_url_token(self):
        text = "  ＫＡＭＡＲ\tTIDAK bagus! 12 https://hotel.test/x  "

        self.assertEqual(
            baseline_text(text),
            "kamar tidak bagus! 12 url",
        )

    def test_ablation_stems_removes_stopwords_and_preserves_negation(self):
        self.assertEqual(
            ablation_text("Kamar membersihkan tidak bersih dan tidak nyaman!"),
            "kamar bersih tidak bersih tidak nyaman",
        )
