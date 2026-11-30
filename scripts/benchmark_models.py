"""Serial CPU latency and process-RSS benchmark for the HOTELINS model bundles."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
DEFAULT_DATASET = ROOT / "Datasets" / "val_gold.jsonl"
DEFAULT_IDS = ROOT / "benchmark_95_ids.txt"
DEFAULT_INDOBERT = (
    ROOT
    / "artifacts"
    / "models"
    / "indobert-benchmark"
    / "selected"
    / "selected"
)
DEFAULT_BASELINE_DIR = ROOT / "artifacts" / "models" / "baseline-v1"
DEFAULT_OUTPUT_DIR = ROOT / "reports" / "testing" / "benchmarks"
EXPECTED_REVIEW_COUNT = 95
MAX_LENGTH = 256
INDOBERT_CLASSIFIER_SHA256 = (
    "36255b9aeefde2e5b8e1f78230f0ba26b70a0edfa771a3ac6d50161808cf219b"
)
BASELINE_MODEL = "baseline.joblib"


class BenchmarkError(RuntimeError):
    """Raised when an input, model artifact, or runtime is not benchmarkable."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_reviews(dataset_path: Path, ids_path: Path) -> list[dict[str, Any]]:
    try:
        requested_ids = [
            int(line.strip())
            for line in ids_path.read_text(encoding="utf-8-sig").splitlines()
            if line.strip()
        ]
    except (OSError, ValueError) as exc:
        raise BenchmarkError(f"Invalid review ID file {ids_path}: {exc}") from exc

    if len(requested_ids) != EXPECTED_REVIEW_COUNT:
        raise BenchmarkError(
            f"Expected exactly {EXPECTED_REVIEW_COUNT} IDs in {ids_path}; "
            f"found {len(requested_ids)}."
        )
    if len(set(requested_ids)) != EXPECTED_REVIEW_COUNT:
        raise BenchmarkError(f"Review IDs in {ids_path} must be unique.")

    selected_ids = set(requested_ids)
    rows_by_id: dict[int, dict[str, Any]] = {}
    try:
        with dataset_path.open(encoding="utf-8") as source:
            for line_number, line in enumerate(source, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise BenchmarkError(
                        f"Invalid JSON at {dataset_path}:{line_number}: {exc}"
                    ) from exc
                if not isinstance(row, dict):
                    raise BenchmarkError(
                        f"Expected an object at {dataset_path}:{line_number}."
                    )
                review_id = row.get("review_id")
                if type(review_id) is not int:
                    raise BenchmarkError(
                        f"review_id must be an integer at {dataset_path}:{line_number}."
                    )
                if review_id in rows_by_id:
                    raise BenchmarkError(f"Duplicate review_id {review_id} in dataset.")
                rows_by_id[review_id] = row
    except OSError as exc:
        raise BenchmarkError(
            f"Cannot read validation dataset {dataset_path}: {exc}"
        ) from exc

    missing = selected_ids - rows_by_id.keys()
    if missing:
        raise BenchmarkError(
            f"{len(missing)} selected review IDs are missing from {dataset_path}."
        )

    reviews = [rows_by_id[review_id] for review_id in requested_ids]
    for row in reviews:
        if not isinstance(row.get("text"), str) or not row["text"].strip():
            raise BenchmarkError(
                f"Selected review_id {row['review_id']} has no usable text."
            )
    return reviews


def schema_contract() -> tuple[list[str], dict[str, int]]:
    from ml.schema import Aspect, Polarity

    aspect_order = [aspect.name for aspect in Aspect]
    polarity_ids = {polarity.name: int(polarity) for polarity in Polarity}
    if len(aspect_order) != 7 or len(polarity_ids) != 4:
        raise BenchmarkError(
            "ml.schema must define exactly seven aspects and four classes."
        )
    return aspect_order, polarity_ids


def validate_indobert_bundle(bundle_dir: Path) -> tuple[str, dict[str, Any]]:
    required = (
        "classifier.safetensors",
        "config.json",
        "experiment.json",
        "special_tokens_map.json",
        "tokenizer.json",
        "tokenizer_config.json",
        "vocab.txt",
    )
    missing = [name for name in required if not (bundle_dir / name).is_file()]
    if missing:
        raise BenchmarkError(
            f"IndoBERT bundle is incomplete at {bundle_dir}; "
            f"missing: {', '.join(missing)}."
        )

    classifier_path = bundle_dir / "classifier.safetensors"
    classifier_hash = sha256_file(classifier_path)
    if classifier_hash != INDOBERT_CLASSIFIER_SHA256:
        raise BenchmarkError(
            "IndoBERT classifier checksum differs from the "
            "owner-confirmed benchmark bundle."
        )

    try:
        experiment = json.loads(
            (bundle_dir / "experiment.json").read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError) as exc:
        raise BenchmarkError(
            f"Cannot read IndoBERT experiment metadata: {exc}"
        ) from exc
    if experiment.get("max_length") != MAX_LENGTH:
        raise BenchmarkError(
            f"Expected IndoBERT max_length={MAX_LENGTH}; "
            f"bundle metadata has {experiment.get('max_length')!r}."
        )
    return classifier_hash, experiment


def validate_baseline_artifact(
    baseline_dir: Path,
    aspect_order: list[str],
    polarity_ids: dict[str, int],
) -> tuple[Path, dict[str, Any]]:
    manifest_path = baseline_dir / "manifest.json"
    model_path = baseline_dir / BASELINE_MODEL
    if not manifest_path.is_file() or not model_path.is_file():
        raise BenchmarkError(
            f"Baseline bundle must contain manifest.json and {BASELINE_MODEL} "
            f"in {baseline_dir}."
        )
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BenchmarkError(f"Cannot read baseline manifest: {exc}") from exc

    if manifest.get("model_version") != "baseline-v1":
        raise BenchmarkError("Baseline manifest is not for model_version baseline-v1.")
    if manifest.get("aspect_order") != aspect_order:
        raise BenchmarkError("Baseline manifest aspect_order differs from ml.schema.")
    if manifest.get("polarity_ids") != polarity_ids:
        raise BenchmarkError("Baseline manifest polarity_ids differs from ml.schema.")
    if manifest.get("preprocessing") != "ablation_text":
        raise BenchmarkError(
            "Baseline preprocessing is not ablation_text; "
            "refusing to guess preprocessing."
        )

    expected_hash = manifest.get("checksums", {}).get(BASELINE_MODEL)
    if not isinstance(expected_hash, str):
        raise BenchmarkError(f"Baseline manifest has no checksum for {BASELINE_MODEL}.")
    actual_hash = sha256_file(model_path)
    if actual_hash != expected_hash:
        raise BenchmarkError(f"Baseline checksum mismatch for {model_path}.")
    return model_path, manifest


def read_process_rss() -> dict[str, int]:
    status_path = Path("/proc/self/status")
    try:
        lines = status_path.read_text(encoding="ascii").splitlines()
    except OSError as exc:
        raise BenchmarkError(
            "Process RSS measurement requires Linux /proc/self/status."
        ) from exc

    values: dict[str, int] = {}
    for line in lines:
        if line.startswith(("VmRSS:", "VmHWM:")):
            key, raw_value, unit = line.split()[:3]
            if unit != "kB":
                raise BenchmarkError(f"Unexpected RSS unit in /proc: {unit}.")
            values[key.rstrip(":")] = int(raw_value) * 1024
    if set(values) != {"VmRSS", "VmHWM"}:
        raise BenchmarkError("Could not read VmRSS and VmHWM from /proc/self/status.")
    return {"rss_bytes": values["VmRSS"], "peak_rss_bytes": values["VmHWM"]}


def nearest_rank(values: list[float], percentile: float) -> float:
    if not values:
        raise BenchmarkError("Cannot calculate a percentile from no measurements.")
    if not 0 < percentile <= 1:
        raise BenchmarkError(f"Invalid percentile: {percentile}.")
    ordered = sorted(values)
    rank = math.ceil(percentile * len(ordered))
    return ordered[rank - 1]


def summarize_latency(latencies_ms: list[float]) -> dict[str, float]:
    return {
        "p50_ms": nearest_rank(latencies_ms, 0.50),
        "median_ms": statistics.median(latencies_ms),
        "p95_ms": nearest_rank(latencies_ms, 0.95),
        "mean_ms": statistics.fmean(latencies_ms),
        "max_ms": max(latencies_ms),
    }


def load_indobert_bundle(bundle_dir: Path):
    """Load the selected bundle using the loader implementation from review/pr-47."""
    from safetensors.torch import load_model
    from transformers import BertConfig, BertModel, BertTokenizerFast

    from ml.train_indobert import AspectClassifier

    experiment = json.loads(
        (bundle_dir / "experiment.json").read_text(encoding="utf-8")
    )
    tokenizer = BertTokenizerFast.from_pretrained(bundle_dir, local_files_only=True)
    encoder = BertModel(BertConfig.from_pretrained(bundle_dir, local_files_only=True))
    model = AspectClassifier(encoder, experiment["dropout"])
    load_model(model, str(bundle_dir / "classifier.safetensors"))
    return model.eval(), tokenizer


def encode_indobert(tokenizer, text: str) -> list[list[int]]:
    from ml.preprocessing import normalize_text

    return tokenizer(
        [normalize_text(text)],
        truncation=True,
        max_length=MAX_LENGTH,
        padding=False,
    )["input_ids"]


def make_indobert_inputs(tokenizer, token_ids):
    return tokenizer.pad(
        {"input_ids": token_ids},
        padding=True,
        return_tensors="pt",
    ).to("cpu")


def _validate_predicted_labels(labels: list[int], review_id: int) -> None:
    from ml.schema import Aspect, Polarity

    if len(labels) != len(Aspect):
        raise BenchmarkError(
            f"Expected {len(Aspect)} predictions for review_id {review_id}; "
            f"got {len(labels)}."
        )
    mapped = []
    for aspect, label in zip(Aspect, labels, strict=True):
        try:
            mapped.append((aspect.name, Polarity(label).name))
        except ValueError as exc:
            raise BenchmarkError(
                f"Invalid polarity id {label} for review_id {review_id}."
            ) from exc
    expected_aspects = tuple(aspect.name for aspect in Aspect)
    if tuple(aspect for aspect, _ in mapped) != expected_aspects:
        raise BenchmarkError("Predicted aspects do not follow the ml.schema order.")


def run_indobert_worker(args: argparse.Namespace) -> dict[str, Any]:
    started_imports = time.perf_counter()
    try:
        import torch
        from safetensors.torch import load_model  # noqa: F401
        from transformers import (
            BertConfig,
            BertModel,
            BertTokenizerFast,
        )  # noqa: F401
    except ImportError as exc:
        raise BenchmarkError(
            "PyTorch, Safetensors, and Transformers are required "
            "for IndoBERT inference."
        ) from exc
    try:
        from ml.preprocessing import normalize_text  # noqa: F401
        from ml.schema import Aspect
        from ml.train_indobert import AspectClassifier  # noqa: F401
    except ImportError as exc:
        raise BenchmarkError(
            f"IndoBERT project inference dependencies are unavailable: {exc}"
        ) from exc

    from_indobert_imports = time.perf_counter() - started_imports
    if torch.version.cuda is not None:
        raise BenchmarkError("Expected a CPU-only PyTorch build, but CUDA is present.")
    if torch.cuda.is_available():
        raise BenchmarkError("CUDA is available; refusing a non-CPU benchmark run.")
    torch.set_num_threads(args.cpu_threads)
    torch.set_num_interop_threads(1)

    rss_after_imports = read_process_rss()
    reviews = read_reviews(args.dataset, args.ids)
    classifier_hash, experiment = validate_indobert_bundle(args.indobert_dir)
    rss_after_dataset = read_process_rss()
    load_started = time.perf_counter()
    try:
        model, tokenizer = load_indobert_bundle(args.indobert_dir)
        model.to("cpu")
        model.eval()
    except Exception as exc:
        raise BenchmarkError(
            f"IndoBERT bundle load failed: {type(exc).__name__}: {exc}"
        ) from exc
    load_seconds = time.perf_counter() - load_started
    rss_after_load = read_process_rss()

    def predict_one(row: dict[str, Any]) -> tuple[float, list[int]]:
        started = time.perf_counter_ns()
        with torch.inference_mode():
            token_ids = encode_indobert(tokenizer, row["text"])
            model_inputs = make_indobert_inputs(tokenizer, token_ids)
            logits = model(model_inputs)
            if tuple(logits.shape) != (1, 7, 4):
                raise BenchmarkError(
                    f"Expected IndoBERT output shape (1, 7, 4); "
                    f"got {tuple(logits.shape)}."
                )
            labels = logits.argmax(-1).tolist()[0]
        elapsed_ms = (time.perf_counter_ns() - started) / 1_000_000
        _validate_predicted_labels(labels, row["review_id"])
        if len(Aspect) != 7:
            raise BenchmarkError("Unexpected aspect count in ml.schema.")
        return elapsed_ms, labels

    warmup_rows = reviews[: args.warmup_count]
    warmup_started = time.perf_counter()
    for row in warmup_rows:
        predict_one(row)
    warmup_seconds = time.perf_counter() - warmup_started
    rss_after_warmup = read_process_rss()

    per_review = []
    for row in reviews:
        latency_ms, _ = predict_one(row)
        per_review.append({"review_id": row["review_id"], "latency_ms": latency_ms})
    rss_after_measurement = read_process_rss()
    latencies = [item["latency_ms"] for item in per_review]

    return {
        "model": "indobert-selected",
        "model_revision": experiment.get("revision"),
        "classifier_sha256": classifier_hash,
        "device": "cpu",
        "cpu_threads": args.cpu_threads,
        "dependency_import_seconds": from_indobert_imports,
        "model_load_seconds": load_seconds,
        "warmup": {
            "review_count": len(warmup_rows),
            "elapsed_seconds": warmup_seconds,
            "review_ids": [row["review_id"] for row in warmup_rows],
        },
        "review_count": len(per_review),
        "latency": summarize_latency(latencies),
        "per_review": per_review,
        "rss": {
            "after_imports": rss_after_imports,
            "after_dataset": rss_after_dataset,
            "after_model_load": rss_after_load,
            "after_warmup": rss_after_warmup,
            "after_measurement": rss_after_measurement,
            "peak_rss_bytes": rss_after_measurement["peak_rss_bytes"],
            "peak_rss_mib": rss_after_measurement["peak_rss_bytes"] / (1024 * 1024),
        },
    }


def run_baseline_worker(args: argparse.Namespace) -> dict[str, Any]:
    started_imports = time.perf_counter()
    try:
        import joblib
        import numpy  # noqa: F401
        import scipy  # noqa: F401
        import sklearn  # noqa: F401
    except ImportError as exc:
        raise BenchmarkError(
            "joblib, NumPy, SciPy, and scikit-learn are required "
            "for baseline inference."
        ) from exc
    try:
        from ml.preprocessing import ablation_text  # noqa: F401
        from ml.schema import Aspect, Polarity
    except ImportError as exc:
        raise BenchmarkError(
            f"Baseline project preprocessing dependencies are unavailable: {exc}"
        ) from exc

    from_baseline_imports = time.perf_counter() - started_imports
    rss_after_imports = read_process_rss()
    reviews = read_reviews(args.dataset, args.ids)
    rss_after_dataset = read_process_rss()
    aspect_order, polarity_ids = schema_contract()
    model_path, manifest = validate_baseline_artifact(
        args.baseline_dir, aspect_order, polarity_ids
    )
    load_started = time.perf_counter()
    try:
        loaded = joblib.load(model_path)
    except Exception as exc:
        raise BenchmarkError(
            f"Baseline bundle load failed: {type(exc).__name__}: {exc}"
        ) from exc
    load_seconds = time.perf_counter() - load_started

    if not isinstance(loaded, tuple) or len(loaded) != 2:
        raise BenchmarkError("Expected baseline.joblib to contain (vectorizer, heads).")
    vectorizer, heads = loaded
    if len(heads) != len(Aspect):
        raise BenchmarkError(
            f"Expected {len(Aspect)} baseline classifiers; got {len(heads)}."
        )
    preprocessor = getattr(vectorizer, "preprocessor", None)
    if getattr(preprocessor, "__name__", None) != manifest["preprocessing"]:
        raise BenchmarkError(
            "Loaded baseline vectorizer preprocessing does not match its manifest."
        )
    valid_polarities = set(Polarity)
    for index, head in enumerate(heads):
        classes = getattr(head, "classes_", None)
        if classes is None or not set(classes).issubset(valid_polarities):
            raise BenchmarkError(
                f"Baseline classifier {index} has classes outside "
                "the polarity contract."
            )

    rss_after_load = read_process_rss()

    def predict_one(row: dict[str, Any]) -> tuple[float, list[int]]:
        started = time.perf_counter_ns()
        features = vectorizer.transform([row["text"]])
        labels = [int(head.predict(features)[0]) for head in heads]
        elapsed_ms = (time.perf_counter_ns() - started) / 1_000_000
        _validate_predicted_labels(labels, row["review_id"])
        return elapsed_ms, labels

    warmup_rows = reviews[: args.warmup_count]
    warmup_started = time.perf_counter()
    for row in warmup_rows:
        predict_one(row)
    warmup_seconds = time.perf_counter() - warmup_started
    rss_after_warmup = read_process_rss()

    per_review = []
    for row in reviews:
        latency_ms, _ = predict_one(row)
        per_review.append({"review_id": row["review_id"], "latency_ms": latency_ms})
    rss_after_measurement = read_process_rss()
    latencies = [item["latency_ms"] for item in per_review]

    return {
        "model": manifest["model_version"],
        "model_preprocessing": manifest["preprocessing"],
        "baseline_sha256": manifest["checksums"][BASELINE_MODEL],
        "device": "cpu",
        "cpu_threads": args.cpu_threads,
        "dependency_import_seconds": from_baseline_imports,
        "model_load_seconds": load_seconds,
        "warmup": {
            "review_count": len(warmup_rows),
            "elapsed_seconds": warmup_seconds,
            "review_ids": [row["review_id"] for row in warmup_rows],
        },
        "review_count": len(per_review),
        "latency": summarize_latency(latencies),
        "per_review": per_review,
        "rss": {
            "after_imports": rss_after_imports,
            "after_dataset": rss_after_dataset,
            "after_model_load": rss_after_load,
            "after_warmup": rss_after_warmup,
            "after_measurement": rss_after_measurement,
            "peak_rss_bytes": rss_after_measurement["peak_rss_bytes"],
            "peak_rss_mib": rss_after_measurement["peak_rss_bytes"] / (1024 * 1024),
        },
    }


def configure_cpu_environment(cpu_threads: int) -> dict[str, str]:
    environment = os.environ.copy()
    environment["CUDA_VISIBLE_DEVICES"] = ""
    environment["TOKENIZERS_PARALLELISM"] = "false"
    for name in (
        "OMP_NUM_THREADS",
        "MKL_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        environment[name] = str(cpu_threads)
    return environment


def package_versions() -> dict[str, str | None]:
    versions: dict[str, str | None] = {}
    for package in (
        "torch",
        "transformers",
        "safetensors",
        "tokenizers",
        "scikit-learn",
        "joblib",
        "numpy",
        "scipy",
        "Sastrawi",
    ):
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            versions[package] = None
    return versions


def run_model_process(
    model_name: str, args: argparse.Namespace, result_path: Path
) -> dict[str, Any]:
    command = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--_worker-model",
        model_name,
        "--_worker-result",
        str(result_path),
        "--dataset",
        str(args.dataset),
        "--ids",
        str(args.ids),
        "--indobert-dir",
        str(args.indobert_dir),
        "--baseline-dir",
        str(args.baseline_dir),
        "--warmup-count",
        str(args.warmup_count),
        "--cpu-threads",
        str(args.cpu_threads),
    ]
    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        env=configure_cpu_environment(args.cpu_threads),
        check=False,
    )
    if completed.returncode != 0:
        details = completed.stderr.strip() or completed.stdout.strip()
        raise BenchmarkError(
            f"{model_name} benchmark process failed with exit code "
            f"{completed.returncode}: {details}"
        )
    if not result_path.is_file():
        raise BenchmarkError(f"{model_name} process returned no result payload.")
    try:
        result = json.loads(result_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BenchmarkError(f"Invalid {model_name} worker result: {exc}") from exc
    return result


def save_results(
    output_dir: Path,
    result: dict[str, Any],
) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    stem = f"benchmark_models_{timestamp}"
    json_path = output_dir / f"{stem}.json"
    csv_path = output_dir / f"{stem}.csv"
    if json_path.exists() or csv_path.exists():
        raise BenchmarkError(f"Benchmark output already exists for {stem}.")

    created: list[Path] = []
    try:
        with json_path.open("x", encoding="utf-8", newline="\n") as output:
            created.append(json_path)
            json.dump(result, output, ensure_ascii=False, indent=2)
            output.write("\n")
        with csv_path.open("x", encoding="utf-8", newline="") as output:
            created.append(csv_path)
            writer = csv.DictWriter(
                output, fieldnames=("model", "review_id", "latency_ms")
            )
            writer.writeheader()
            for model_result in result["models"]:
                for measurement in model_result["per_review"]:
                    writer.writerow(
                        {
                            "model": model_result["model"],
                            "review_id": measurement["review_id"],
                            "latency_ms": f"{measurement['latency_ms']:.6f}",
                        }
                    )
    except OSError as exc:
        for path in created:
            path.unlink(missing_ok=True)
        raise BenchmarkError(f"Could not save benchmark results: {exc}") from exc
    return json_path, csv_path


def run_parent(args: argparse.Namespace) -> int:
    if args.warmup_count < 0 or args.warmup_count >= EXPECTED_REVIEW_COUNT:
        raise BenchmarkError(
            f"warmup-count must be between 0 and {EXPECTED_REVIEW_COUNT - 1}."
        )
    if args.cpu_threads < 1:
        raise BenchmarkError("cpu-threads must be at least 1.")

    reviews = read_reviews(args.dataset, args.ids)
    aspect_order, polarity_ids = schema_contract()
    baseline_path, _ = validate_baseline_artifact(
        args.baseline_dir, aspect_order, polarity_ids
    )
    classifier_hash, experiment = validate_indobert_bundle(args.indobert_dir)

    environment = configure_cpu_environment(args.cpu_threads)
    with tempfile.TemporaryDirectory(prefix="hotelins-benchmark-") as temp_dir:
        temp_path = Path(temp_dir)
        indobert = run_model_process(
            "indobert", args, temp_path / "indobert.json"
        )
        baseline = run_model_process(
            "baseline", args, temp_path / "baseline.json"
        )

    if indobert["review_count"] != EXPECTED_REVIEW_COUNT:
        raise BenchmarkError("IndoBERT did not benchmark exactly 95 reviews.")
    if baseline["review_count"] != EXPECTED_REVIEW_COUNT:
        raise BenchmarkError("Baseline did not benchmark exactly 95 reviews.")
    if [row["review_id"] for row in indobert["per_review"]] != [
        row["review_id"] for row in baseline["per_review"]
    ]:
        raise BenchmarkError("Model processes did not benchmark the same review IDs.")

    result = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "benchmark": "HOTELINS serial CPU model comparison",
        "device": "cpu",
        "cpu_threads": args.cpu_threads,
        "warmup_count_per_model": args.warmup_count,
        "percentile_method": "nearest-rank",
        "p95_rank": math.ceil(0.95 * EXPECTED_REVIEW_COUNT),
        "review_count": len(reviews),
        "aspect_order": aspect_order,
        "polarity_ids": polarity_ids,
        "dataset": {
            "path": str(args.dataset.relative_to(ROOT))
            if args.dataset.is_relative_to(ROOT)
            else str(args.dataset),
            "sha256": sha256_file(args.dataset),
        },
        "sample_ids": {
            "path": str(args.ids.relative_to(ROOT))
            if args.ids.is_relative_to(ROOT)
            else str(args.ids),
            "sha256": sha256_file(args.ids),
            "ordered_ids": [row["review_id"] for row in reviews],
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "available_cpu_count": os.cpu_count(),
            "packages": package_versions(),
            "cuda_visible_devices": environment["CUDA_VISIBLE_DEVICES"],
        },
        "indobert_bundle": {
            "path": str(args.indobert_dir.relative_to(ROOT))
            if args.indobert_dir.is_relative_to(ROOT)
            else str(args.indobert_dir),
            "classifier_sha256": classifier_hash,
            "source_ref": "review/pr-47",
            "source_revision": experiment.get("revision"),
        },
        "baseline_bundle": {
            "path": str(baseline_path.relative_to(ROOT))
            if baseline_path.is_relative_to(ROOT)
            else str(baseline_path),
            "model_version": "baseline-v1",
        },
        "models": [indobert, baseline],
        "notes": [
            "One review per call; models ran in separate child processes.",
            "No review text or prediction labels are written to the result files.",
            "Peak RSS is process VmHWM and includes model loading and warm-up.",
        ],
    }

    json_path, csv_path = save_results(args.output_dir, result)
    for model_result in result["models"]:
        latency = model_result["latency"]
        print(
            "{}: n={} load={:.3f}s warmup={} ({:.3f}s) "
            "p50={:.3f}ms p95={:.3f}ms mean={:.3f}ms max={:.3f}ms "
            "peak_rss={:.1f}MiB".format(
                model_result["model"],
                model_result["review_count"],
                model_result["model_load_seconds"],
                model_result["warmup"]["review_count"],
                model_result["warmup"]["elapsed_seconds"],
                latency["p50_ms"],
                latency["p95_ms"],
                latency["mean_ms"],
                latency["max_ms"],
                model_result["rss"]["peak_rss_mib"],
            )
        )
    print(f"JSON: {json_path}")
    print(f"CSV: {csv_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--ids", type=Path, default=DEFAULT_IDS)
    parser.add_argument("--indobert-dir", type=Path, default=DEFAULT_INDOBERT)
    parser.add_argument("--baseline-dir", type=Path, default=DEFAULT_BASELINE_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--warmup-count", type=int, default=5)
    parser.add_argument("--cpu-threads", type=int, default=1)
    parser.add_argument(
        "--_worker-model",
        choices=("indobert", "baseline"),
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--_worker-result",
        type=Path,
        help=argparse.SUPPRESS,
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        if args._worker_model:
            if args._worker_result is None:
                raise BenchmarkError("Internal worker mode requires a result path.")
            if args._worker_model == "indobert":
                result = run_indobert_worker(args)
            else:
                result = run_baseline_worker(args)
            args._worker_result.write_text(
                json.dumps(result, ensure_ascii=False), encoding="utf-8"
            )
            return 0
        return run_parent(args)
    except BenchmarkError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
