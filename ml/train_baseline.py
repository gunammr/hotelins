"""Grid TF-IDF + tujuh Logistic Regression pada train dan validation."""

import argparse
import hashlib
import json
import platform
import time
import warnings
from importlib.metadata import version
from itertools import product
from pathlib import Path

import joblib
import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from ml.evaluate import evaluate_predictions, load_split
from ml.preprocessing import ablation_text, baseline_text
from ml.schema import SCHEMA_VERSION, Aspect, Polarity


def fit_heads(x, y, validation, params):
    heads = []
    columns = []
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        for labels in y.T:
            head = LogisticRegression(**params).fit(x, labels)
            heads.append(head)
            columns.append(head.predict(validation))
    return heads, np.column_stack(columns)


def predictions(labels):
    return [
        {
            "schema_version": SCHEMA_VERSION,
            "model_version": "baseline-sprint1",
            "aspects": [
                {"aspect": aspect.name, "polarity": Polarity(label).name}
                for aspect, label in zip(Aspect, row, strict=True)
            ],
        }
        for row in labels
    ]


def train(config, manifest, data_dir, output):
    started = time.monotonic()
    train_rows = load_split(manifest, data_dir, "train")
    val = load_split(manifest, data_dir, "val")
    y = np.array([row["targets"] for row in train_rows])
    gold = [row["targets"] for row in val]
    best_score = -1.0
    runs = []
    for preprocess in (baseline_text, ablation_text):
        for ngram in config["ngrams"]:
            vectorizer = TfidfVectorizer(
                preprocessor=preprocess,
                token_pattern=r"(?u)\b\w+\b",
                ngram_range=tuple(ngram),
                min_df=config["min_df"],
                max_features=config["max_features"],
            )
            x = vectorizer.fit_transform(row["text"] for row in train_rows)
            v = vectorizer.transform(row["text"] for row in val)
            for c, weight in product(config["C"], config["class_weight"]):
                params = dict(
                    C=c,
                    class_weight=weight,
                    random_state=config["seed"],
                    max_iter=config["max_iter"],
                )
                heads, labels = fit_heads(x, y, v, params)
                report = evaluate_predictions(gold, predictions(labels))
                score = report["mean_macro_f1"]
                run = dict(
                    preprocessing=preprocess.__name__,
                    ngram=ngram,
                    **params,
                    mean_macro_f1=score,
                )
                runs.append(run)
                if score > best_score:
                    best_score = score
                    best = run
                    best_report = report
                    best_model = (vectorizer, heads)
                    best_labels = labels
    output.mkdir(parents=True, exist_ok=False)
    joblib.dump(best_model, output / "baseline.joblib")
    np.save(output / "validation-target-predictions.npy", best_labels)
    summary = dict(
        runs=runs,
        selected=best,
        validation=best_report,
        config=config,
        train_records=len(train_rows),
        val_records=len(val),
        manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),
        elapsed_seconds=time.monotonic() - started,
        python=platform.python_version(),
        platform=platform.platform(),
        versions={
            p: version(p)
            for p in ("scikit-learn", "Sastrawi", "numpy", "scipy", "joblib")
        },
    )
    (output / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(best), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("ml/configs/baseline.json"))
    parser.add_argument("--manifest", type=Path, default=Path("data/manifests/v1.json"))
    parser.add_argument("--data-dir", type=Path, default=Path("data/processed/v1"))
    parser.add_argument(
        "--output", type=Path, default=Path("artifacts/models/m13-run1")
    )
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output sudah tersedia. Gunakan direktori run baru.")
    train(
        json.loads(args.config.read_text()), args.manifest, args.data_dir, args.output
    )


if __name__ == "__main__":
    main()
