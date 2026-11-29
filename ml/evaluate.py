"""Evaluasi ABSA pada split validation dengan urutan aspek dan kelas F2."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from ml.inference import ModelLoadError, load_predictor
from ml.schema import SCHEMA_VERSION, Aspect, Polarity, validate_prediction


def evaluate_predictions(targets, predictions):
    """Pasangkan target dengan output Predictor.predict dalam urutan input."""
    matrices = {aspect: [[0 for _ in Polarity] for _ in Polarity] for aspect in Aspect}
    model_version = None
    count = 0
    for labels, prediction in zip(targets, predictions, strict=True):
        validate_prediction(prediction)
        if model_version is None:
            model_version = prediction["model_version"]
        if prediction["model_version"] != model_version:
            raise ValueError("Versi model berbeda dalam satu evaluasi.")
        for aspect, actual, result in zip(
            Aspect, labels, prediction["aspects"], strict=True
        ):
            if type(actual) is not int:
                raise ValueError("Target harus berupa ID kelas integer.")
            matrices[aspect][Polarity(actual)][Polarity[result["polarity"]]] += 1
        count += 1
    if not count:
        raise ValueError("Split validation kosong.")

    per_aspect = {}
    for aspect, matrix in matrices.items():
        classes = {}
        for label in Polarity:
            support = sum(matrix[label])
            predicted = sum(row[label] for row in matrix)
            tp = matrix[label][label]
            denominator = support + predicted
            classes[label.name] = {
                "support": support,
                "zero_support": support == 0,
                "precision": tp / predicted if predicted else 0.0,
                "recall": tp / support if support else 0.0,
                "f1": 2 * tp / denominator if denominator else 0.0,
            }
        per_aspect[aspect.name] = {
            "confusion_matrix": matrix,
            "per_class": classes,
            "macro_f1": sum(row["f1"] for row in classes.values()) / len(Polarity),
        }
    return {
        "split": "val",
        "model_version": model_version,
        "review_count": count,
        "class_order": [label.name for label in Polarity],
        "per_aspect": per_aspect,
        "mean_macro_f1": sum(row["macro_f1"] for row in per_aspect.values())
        / len(Aspect),
    }


def load_split(manifest_path, data_dir, split):
    if split not in ("train", "val", "test"):
        raise ValueError("Split tidak dikenal.")
    manifest = json.loads(manifest_path.read_bytes())
    if (
        manifest["manifest_version"] != "1.0"
        or manifest["schema_version"] != SCHEMA_VERSION
        or manifest["aspect_order"] != [aspect.name for aspect in Aspect]
        or manifest["polarity_ids"] != {p.name: p.value for p in Polarity}
        or manifest["issues"]
    ):
        raise ValueError("Manifest tidak sesuai kontrak data F2.")
    (entry,) = [item for item in manifest["outputs"] if item["split"] == split]
    content = (data_dir / f"{split}.jsonl").read_bytes()
    if (
        entry["file"] != f"{split}.jsonl"
        or hashlib.sha256(content).hexdigest() != entry["sha256"]
        or len(content) != entry["bytes"]
    ):
        raise ValueError(f"Berkas {split} tidak cocok dengan manifest.")
    rows = [json.loads(line) for line in content.split(b"\n") if line]
    if len(rows) != entry["records"] or len({r["review_id"] for r in rows}) != len(
        rows
    ):
        raise ValueError("Jumlah record atau ID validation tidak valid.")
    return rows


def load_validation(manifest_path, data_dir):
    return load_split(manifest_path, data_dir, "val")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--split", choices=["val"], default="val")
    parser.add_argument("--manifest", type=Path, default=Path("data/manifests/v1.json"))
    parser.add_argument("--data-dir", type=Path, default=Path("data/processed/v1"))
    args = parser.parse_args(argv)
    try:
        rows = load_validation(args.manifest, args.data_dir)
        predictor = load_predictor(args.model_dir)
        predictions = predictor.predict([row["text"] for row in rows])
        report = evaluate_predictions([row["targets"] for row in rows], predictions)
    except (OSError, ValueError, TypeError, KeyError, ModelLoadError) as exc:
        print(f"Evaluasi gagal: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
