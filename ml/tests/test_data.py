"""Independent QA fixtures, not model accuracy tests."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ml.data import (
    audit,
    clean_plan,
    load_rows,
    main,
    normalize,
    prepare_outputs,
    read_contract,
    verify_manifest,
)


class DatasetTests(unittest.TestCase):
    def test_export_is_deterministic_and_verification_rejects_tampering(self):
        with tempfile.TemporaryDirectory() as folder:
            raw, rules = self.make_sources(folder)
            source = raw / "train_silver.jsonl"
            row = json.loads(source.read_text())
            row["labels"] = [{"aspect": "Lokasi", "polarity": "NEGATIF"}]
            source.write_text(json.dumps(row) + "\n", encoding="utf-8")
            before = {p.name: p.read_bytes() for p in raw.iterdir()}
            out = Path(folder) / "processed"
            manifest = Path(folder) / "manifest.json"
            args = [
                "--raw-dir",
                str(raw),
                "--rules",
                str(rules),
                "--out-dir",
                str(out),
                "--manifest",
                str(manifest),
            ]
            with patch("ml.data.EXPECTED_COUNTS", {"train": 1, "val": 1, "test": 1}):
                self.assertEqual(main(args), 0)
                initial = manifest.read_bytes()
                train = json.loads((out / "train.jsonl").read_text())
                self.assertEqual(train["targets"], [1, 3, 3, 3, 3, 3, 3])
                self.assertEqual(train["text"], row["text"])
                val = json.loads((out / "val.jsonl").read_text())
                self.assertEqual(val["targets"], [3] * 7)
                self.assertEqual(main(args), 0)
                self.assertEqual(manifest.read_bytes(), initial)
                self.assertEqual(main(args + ["--verify-manifest"]), 0)
                (out / "test.jsonl").write_text("tampered", encoding="utf-8")
                self.assertEqual(main(args + ["--verify-manifest"]), 1)
                self.assertEqual(main(args), 1)
                self.assertEqual((out / "test.jsonl").read_text(), "tampered")
                self.assertFalse(json.loads(initial)["training_ready"])
            self.assertEqual(before, {p.name: p.read_bytes() for p in raw.iterdir()})

    def test_export_filters_train_only_and_rejects_gold_conflicts(self):
        with tempfile.TemporaryDirectory() as folder:
            raw, rules = self.make_sources(folder)
            path = raw / "train_silver.jsonl"
            row = json.loads(path.read_text())
            duplicate = dict(row, review_id=9)
            overlap = dict(row, review_id=10, text="contoh 2")
            path.write_text(
                "".join(json.dumps(x) + "\n" for x in [duplicate, overlap, row]),
                encoding="utf-8",
            )
            with patch("ml.data.EXPECTED_COUNTS", {"train": 3, "val": 1, "test": 1}):
                report = audit(raw, rules)
                outputs = prepare_outputs(report, raw, rules)
                self.assertEqual(json.loads(outputs["train.jsonl"])["review_id"], 1)
                self.assertEqual(json.loads(outputs["val.jsonl"])["review_id"], 2)
                self.assertEqual(json.loads(outputs["test.jsonl"])["review_id"], 3)
                gold = raw / "test_gold.jsonl"
                gold.write_text((raw / "val_gold.jsonl").read_text(), encoding="utf-8")
                with self.assertRaises(ValueError):
                    prepare_outputs(audit(raw, rules), raw, rules)

    def test_export_rejects_raw_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            raw, rules = self.make_sources(folder)
            self.assertEqual(
                main(
                    [
                        "--raw-dir",
                        str(raw),
                        "--out-dir",
                        str(raw / "out"),
                        "--rules",
                        str(rules),
                        "--manifest",
                        str(Path(folder) / "manifest.json"),
                    ]
                ),
                1,
            )
            self.assertFalse((raw / "out").exists())

    def make_sources(self, folder):
        raw = Path(folder) / "raw"
        raw.mkdir()
        for number, filename in enumerate(
            ("train_silver.jsonl", "val_gold.jsonl", "test_gold.jsonl"), 1
        ):
            row = {
                "review_id": number,
                "corpus_review_id": number,
                "text": f"contoh {number}",
                "hotel": "hotel",
                "city": "kota",
                "rating": 5,
                "verified": True,
                "labels": [],
            }
            (raw / filename).write_text(json.dumps(row) + "\n", encoding="utf-8")
        return raw, Path(__file__).resolve().parents[2] / "RULES.md"

    def test_manifest_detects_source_and_plan_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            raw, rules = self.make_sources(folder)
            with patch("ml.data.EXPECTED_COUNTS", {"train": 1, "val": 1, "test": 1}):
                report = audit(raw, rules)
                manifest = Path(folder) / "manifest.json"
                original = json.dumps(report)
                manifest.write_text(original, encoding="utf-8")
                self.assertEqual(verify_manifest(manifest, raw, rules), report)
                self.assertEqual(manifest.read_text(encoding="utf-8"), original)
                report["plan"]["retained_train_ids"] = [999]
                manifest.write_text(json.dumps(report), encoding="utf-8")
                with self.assertRaises(ValueError):
                    verify_manifest(manifest, raw, rules)
                manifest.write_text(original, encoding="utf-8")
                source = raw / "train_silver.jsonl"
                source.write_text(
                    source.read_text(encoding="utf-8").replace("contoh", "berubah"),
                    encoding="utf-8",
                )
                with self.assertRaises(ValueError):
                    verify_manifest(manifest, raw, rules)

    def test_count_mismatch_fails_cli_and_cannot_authorize_training(self):
        with tempfile.TemporaryDirectory() as folder:
            raw, rules = self.make_sources(folder)
            manifest = Path(folder) / "manifest.json"
            self.assertEqual(
                main(
                    [
                        "--raw-dir",
                        str(raw),
                        "--rules",
                        str(rules),
                        "--manifest",
                        str(manifest),
                    ]
                ),
                1,
            )
            report = json.loads(manifest.read_text(encoding="utf-8"))
            self.assertFalse(report["training_ready"])
            self.assertEqual(len(report["issues"]), 3)

    def test_invalid_json_and_utf8_fail_without_manifest(self):
        for content in (b"{broken", b"\xff"):
            with self.subTest(content=content), tempfile.TemporaryDirectory() as folder:
                raw, rules = self.make_sources(folder)
                (raw / "train_silver.jsonl").write_bytes(content)
                manifest = Path(folder) / "manifest.json"
                self.assertEqual(
                    main(
                        [
                            "--raw-dir",
                            str(raw),
                            "--rules",
                            str(rules),
                            "--manifest",
                            str(manifest),
                        ]
                    ),
                    1,
                )
                self.assertFalse(manifest.exists())

    def test_repository_contract_can_be_read(self):
        aspects, polarities = read_contract(
            Path(__file__).resolve().parents[2] / "RULES.md"
        )
        self.assertEqual(len(aspects), 7)
        self.assertEqual(polarities, {"POSITIF", "NEGATIF", "NETRAL"})

    def test_normalization_preserves_negation_and_punctuation(self):
        self.assertEqual(normalize("  ＴIDAK\n BAGUS! "), "tidak bagus!")
        self.assertNotEqual(normalize("bagus"), normalize("tidak bagus"))
        self.assertNotEqual(normalize("bagus"), normalize("bagus!"))

    def test_load_rows_preserves_unicode_line_separator_inside_record(self):
        with tempfile.TemporaryDirectory() as folder:
            raw, _ = self.make_sources(folder)
            path = raw / "train_silver.jsonl"
            row = json.loads(path.read_text(encoding="utf-8"))
            row["text"] = "Hotel bagus\u2028dan nyaman"
            path.write_text(
                json.dumps(row, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )

            rows = load_rows(path, {"Lokasi"}, {"POSITIF"})

            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["text"], row["text"])

    def test_gold_priority_and_lowest_id(self):
        plan = clean_plan(
            {
                "train": [
                    {"review_id": 9, "text": " A "},
                    {"review_id": 2, "text": "a"},
                    {"review_id": 3, "text": "gold"},
                ],
                "val": [{"review_id": 4, "text": "GOLD"}],
                "test": [],
            }
        )
        self.assertEqual(plan["retained_train_ids"], [2])
        self.assertEqual(
            [x["reason"] for x in plan["exclusions"]],
            ["gold_overlap", "train_duplicate"],
        )

    def test_gold_conflict_is_reported_without_editing_gold(self):
        row = {"review_id": 1, "text": "same"}
        splits = {"train": [], "val": [row], "test": [dict(row, review_id=2)]}
        self.assertEqual(len(clean_plan(splits)["gold_conflicts"]), 1)
        self.assertEqual(splits["val"], [row])

    def test_schema_rejects_invalid_records_and_accepts_empty_labels(self):
        valid = {
            "review_id": 1,
            "corpus_review_id": 2,
            "text": "contoh",
            "hotel": "hotel",
            "city": "kota",
            "rating": 5,
            "verified": True,
            "labels": [],
        }
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "fixture.jsonl"
            path.write_text(json.dumps(valid) + "\n", encoding="utf-8")
            self.assertEqual(len(load_rows(path, {"Lokasi"}, {"POSITIF"})), 1)
            invalid = [
                {"rating": True},
                {"text": " "},
                {"verified": "true"},
                {"labels": None},
                {"labels": [{"aspect": "asing", "polarity": "POSITIF"}]},
                {"labels": [{"aspect": "Lokasi", "polarity": "NETRAL"}]},
                {"labels": [{"aspect": "Lokasi", "polarity": "POSITIF"}] * 2},
            ]
            for change in invalid:
                with self.subTest(change=change):
                    path.write_text(json.dumps(valid | change), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_rows(path, {"Lokasi"}, {"POSITIF"})
            path.write_text((json.dumps(valid) + "\n") * 2, encoding="utf-8")
            with self.assertRaises(ValueError):
                load_rows(path, {"Lokasi"}, {"POSITIF"})

    def test_cannot_write_manifest_into_raw(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "train_silver.jsonl"
            target.write_text("original", encoding="utf-8")
            self.assertEqual(main(["--raw-dir", folder, "--manifest", str(target)]), 1)
            self.assertEqual(target.read_text(encoding="utf-8"), "original")

    def test_missing_source_returns_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(main(["--rules", str(Path(folder) / "missing.md")]), 1)


if __name__ == "__main__":
    unittest.main()
