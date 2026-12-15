"""Periksa hotel-disjoint, cakupan gold, dan pemulihan state epoch."""

import importlib.util
import random
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from ml.cv_group_kfold import fold_identity, identity_text, make_folds


@unittest.skipUnless(
    importlib.util.find_spec("sklearn"), "scikit-learn belum terpasang"
)
class GroupFoldTests(unittest.TestCase):
    def test_gold_once_and_no_hotel_crosses_train_eval(self):
        rows = []
        for hotel_id in range(25):
            hotel = f"hotel-{hotel_id}"
            rating = hotel_id % 5 + 1
            for source, split in (("silver", "train"), ("gold", "val")):
                rows.append(
                    {
                        "review_id": len(rows) + 1,
                        "split": split,
                        "source": source,
                        "hotel_group": hotel,
                        "rating": rating,
                    }
                )
        folds = make_folds(rows)
        self.assertEqual(len(folds), 5)
        seen = set()
        for _, silver, gold, _, _ in folds:
            self.assertTrue(silver)
            self.assertTrue(gold)
            self.assertEqual({row["source"] for row in silver}, {"silver"})
            self.assertEqual({row["source"] for row in gold}, {"gold"})
            self.assertFalse(
                {row["hotel_group"] for row in silver}
                & {row["hotel_group"] for row in gold}
            )
            seen.update(row["review_id"] for row in gold)
        self.assertEqual(len(seen), 25)

    def test_resume_identity_changes_with_train_membership(self):
        gold = [{"split": "test", "review_id": 7}]
        config = {"C": 1.0}
        first = fold_identity(
            "baseline",
            1,
            [{"split": "train", "review_id": 1}],
            gold,
            config,
            "manifest",
        )
        second = fold_identity(
            "baseline",
            1,
            [{"split": "train", "review_id": 2}],
            gold,
            config,
            "manifest",
        )
        self.assertNotEqual(first, second)

    def test_preprocessed_cache_matches_original_tfidf_features(self):
        from sklearn.feature_extraction.text import TfidfVectorizer

        from ml.preprocessing import ablation_text

        raw = ["Kamar TIDAK bersih", "Pelayanan baik dan kamar bagus"]
        settings = {"token_pattern": r"(?u)\b\w+\b", "ngram_range": (1, 2)}
        direct = TfidfVectorizer(preprocessor=ablation_text, **settings).fit_transform(
            raw
        )
        cached = TfidfVectorizer(preprocessor=identity_text, **settings).fit_transform(
            [ablation_text(text) for text in raw]
        )
        self.assertEqual((direct != cached).nnz, 0)


@unittest.skipUnless(importlib.util.find_spec("torch"), "PyTorch belum terpasang")
class CheckpointTests(unittest.TestCase):
    def test_epoch_restores_model_optimizer_scheduler_and_shuffle_rng(self):
        import torch

        from ml.checkpointing import restore_epoch, save_epoch

        with TemporaryDirectory() as directory:
            path = Path(directory) / "epoch-1.pt"
            model = torch.nn.Linear(2, 2)
            optimizer = torch.optim.AdamW(model.parameters(), lr=0.01)
            scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda _: 1.0)
            rng = random.Random(42)
            optimizer.zero_grad()
            model(torch.ones(1, 2)).sum().backward()
            optimizer.step()
            scheduler.step()
            saved_weights = [value.detach().clone() for value in model.parameters()]
            saved_optimizer = {
                key: value.detach().clone()
                for key, value in optimizer.state[next(model.parameters())].items()
                if isinstance(value, torch.Tensor)
            }
            saved_rng_state = rng.getstate()
            save_epoch(path, model, optimizer, scheduler, 1, {"fold": 1}, {}, rng)
            with torch.no_grad():
                for value in model.parameters():
                    value.zero_()
                for value in optimizer.state[next(model.parameters())].values():
                    if isinstance(value, torch.Tensor):
                        value.zero_()
            rng.random()
            epoch, _ = restore_epoch(
                path, model, optimizer, scheduler, {"fold": 1}, rng, "cpu"
            )
            self.assertEqual(epoch, 1)
            self.assertEqual(rng.getstate(), saved_rng_state)
            for actual, expected in zip(model.parameters(), saved_weights, strict=True):
                self.assertTrue(torch.equal(actual, expected))
            for key, expected in saved_optimizer.items():
                self.assertTrue(
                    torch.equal(
                        optimizer.state[next(model.parameters())][key], expected
                    )
                )
            self.assertEqual(scheduler.last_epoch, 1)
