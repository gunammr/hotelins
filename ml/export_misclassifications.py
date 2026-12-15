"""Ekspor perbandingan prediksi dua bundle pada test gold ke artefak lokal privat."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from ml.evaluate import load_split
from ml.inference import load_predictor
from ml.schema import Aspect, Polarity, validate_prediction


def safe_csv_text(value):
    """Cegah teks ulasan dieksekusi sebagai formula saat CSV dibuka di spreadsheet."""
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def predictions_for(predictor, rows, batch_size):
    predictions = []
    for start in range(0, len(rows), batch_size):
        batch = predictor.predict(
            [row["text"] for row in rows[start : start + batch_size]]
        )
        if len(batch) != len(rows[start : start + batch_size]):
            raise ValueError("Jumlah prediksi tidak cocok dengan jumlah ulasan.")
        for prediction in batch:
            validate_prediction(prediction)
        predictions.extend(batch)
    return predictions


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--baseline-dir", type=Path, default=Path("artifacts/models/baseline-v1")
    )
    parser.add_argument(
        "--indobert-dir", type=Path, default=Path("artifacts/models/indobert-m23")
    )
    parser.add_argument("--manifest", type=Path, default=Path("data/manifests/v1.json"))
    parser.add_argument("--data-dir", type=Path, default=Path("data/processed/v1"))
    parser.add_argument(
        "--output", type=Path, default=Path("artifacts/cv/misclassifications.csv")
    )
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args(argv)
    if args.batch_size < 1:
        parser.error("--batch-size harus positif.")
    rows = load_split(args.manifest, args.data_dir, "test")
    baseline = predictions_for(
        load_predictor(str(args.baseline_dir)), rows, args.batch_size
    )
    indobert = predictions_for(
        load_predictor(str(args.indobert_dir)), rows, args.batch_size
    )
    if [p["model_version"] for p in baseline] != ["baseline-v1"] * len(rows):
        raise ValueError("Bundle baseline tidak memakai model_version=baseline-v1.")
    if [p["model_version"] for p in indobert] != ["indobert-m23"] * len(rows):
        raise ValueError("Bundle IndoBERT tidak memakai model_version=indobert-m23.")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    by_aspect = {aspect.name: Counter() for aspect in Aspect}
    with args.output.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            ["review_id", "text", "aspect", "gold", "baseline_pred", "indobert_pred"]
        )
        for row, base, bert in zip(rows, baseline, indobert, strict=True):
            for aspect, gold_id, b, i in zip(
                Aspect, row["targets"], base["aspects"], bert["aspects"], strict=True
            ):
                gold = Polarity(gold_id).name
                base_label = b["polarity"]
                bert_label = i["polarity"]
                if base_label == gold and bert_label == gold:
                    category = "both_correct"
                elif base_label != gold and bert_label == gold:
                    category = "only_baseline_wrong"
                elif base_label == gold and bert_label != gold:
                    category = "only_indobert_wrong"
                else:
                    category = "both_wrong"
                counts[category] += 1
                by_aspect[aspect.name][category] += 1
                writer.writerow(
                    [
                        row["review_id"],
                        safe_csv_text(row["text"]),
                        aspect.name,
                        gold,
                        base_label,
                        bert_label,
                    ]
                )
    categories = (
        "only_baseline_wrong",
        "only_indobert_wrong",
        "both_wrong",
        "both_correct",
    )
    summary = {
        "unit": "review-aspect pair",
        "review_count": len(rows),
        "pair_count": len(rows) * len(Aspect),
        "counts": {name: counts[name] for name in categories},
        "per_aspect": {
            name: {category: value[category] for category in categories}
            for name, value in by_aspect.items()
        },
        "csv": str(args.output),
        "note": "Private test text: keep artifacts/cv out of Git; formula-like text is CSV-escaped.",
    }
    summary_path = args.output.with_suffix(".summary.json")
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
