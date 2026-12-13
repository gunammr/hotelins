"""CV hotel-disjoint pasca-freeze: train silver, evaluasi gold per fold."""

import argparse
import hashlib
import json
import os
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from statistics import mean, stdev

from ml.data import SPLITS, load_rows, normalize, read_contract, verify_manifest
from ml.evaluate import evaluate_predictions, load_split
from ml.schema import Aspect

FOLDS = 5
SEED = 42


def fingerprint(value):
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        temporary.write_text(
            json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def identity_text(value):
    return value


def preprocess_chunk(chunk, name):
    from ml.preprocessing import ablation_text, baseline_text

    preprocess = {"ablation_text": ablation_text, "baseline_text": baseline_text}[name]
    return [(index, preprocess(text)) for index, text in chunk]


def prepare_baseline_texts(rows, config, manifest_hash, jobs, artifact_dir):
    """Cache preprocessing teks saja; tiap fold tetap fit TF-IDF pada silver sendiri."""
    identity = fingerprint(
        {
            "manifest_sha256": manifest_hash,
            "preprocessing": config["preprocessing"],
            "preprocessing_code_sha256": hashlib.sha256(
                Path("ml/preprocessing.py").read_bytes()
            ).hexdigest(),
        }
    )
    path = artifact_dir / f"preprocessed-{identity}.json"
    if path.exists():
        cached = json.loads(path.read_text(encoding="utf-8"))
        if cached.get("identity") != identity or len(cached.get("texts", [])) != len(
            rows
        ):
            raise ValueError("Cache preprocessing tidak cocok dengan input CV.")
        texts = cached["texts"]
    else:
        texts = [None] * len(rows)
        chunks = [
            [(i, rows[i]["text"]) for i in range(start, len(rows), jobs)]
            for start in range(jobs)
        ]
        if jobs == 1:
            completed = [preprocess_chunk(chunks[0], config["preprocessing"])]
        else:
            with ProcessPoolExecutor(max_workers=jobs) as pool:
                completed = list(
                    pool.map(
                        preprocess_chunk,
                        chunks,
                        [config["preprocessing"]] * len(chunks),
                    )
                )
        for chunk in completed:
            for index, value in chunk:
                texts[index] = value
        if any(value is None for value in texts):
            raise ValueError("Preprocessing CV tidak lengkap.")
        write_json(path, {"identity": identity, "texts": texts})
    for row, value in zip(rows, texts, strict=True):
        row["cv_text"] = value


def load_joined_rows(manifest, data_dir, raw_dir, rules):
    """Tambahkan hotel/rating dari raw terverifikasi tanpa mengubah split processed."""
    verify_manifest(manifest, raw_dir, rules, data_dir)
    aspects, polarities = read_contract(rules)
    joined = []
    for split, filename in SPLITS.items():
        source = {
            row["review_id"]: row
            for row in load_rows(raw_dir / filename, aspects, polarities)
        }
        for row in load_split(manifest, data_dir, split):
            original = source[row["review_id"]]
            if original["text"] != row["text"]:
                raise ValueError(
                    f"Teks {split}/{row['review_id']} tidak cocok dengan raw."
                )
            if split != "train" and original["verified"] is not True:
                raise ValueError("Fold gold berisi label belum terverifikasi.")
            joined.append(
                {
                    **row,
                    "split": split,
                    "source": "silver" if split == "train" else "gold",
                    "hotel_group": normalize(original["hotel"]),
                    "rating": original["rating"],
                }
            )
    return joined


def make_folds(rows):
    """Bagi seluruh baris menurut strata source+rating dan grup hotel."""
    from sklearn.model_selection import StratifiedGroupKFold

    if len({row["hotel_group"] for row in rows}) < FOLDS:
        raise ValueError("Jumlah hotel lebih kecil dari lima fold.")
    strata = [f"{row['source']}:{row['rating']}" for row in rows]
    groups = [row["hotel_group"] for row in rows]
    splitter = StratifiedGroupKFold(n_splits=FOLDS, shuffle=True, random_state=SEED)
    folds = []
    eval_ids = set()
    for number, (train_idx, held_idx) in enumerate(
        splitter.split(rows, strata, groups), start=1
    ):
        silver = [rows[i] for i in train_idx if rows[i]["source"] == "silver"]
        gold = [rows[i] for i in held_idx if rows[i]["source"] == "gold"]
        train_hotels = {row["hotel_group"] for row in silver}
        eval_hotels = {row["hotel_group"] for row in gold}
        if not silver or not gold or train_hotels & eval_hotels:
            raise ValueError(
                f"Fold {number} kosong atau hotel bocor lintas train/eval."
            )
        for row in gold:
            key = (row["split"], row["review_id"])
            if key in eval_ids:
                raise ValueError("Gold dievaluasi lebih dari sekali.")
            eval_ids.add(key)
        folds.append((number, silver, gold, len(train_hotels), len(eval_hotels)))
    expected = sum(row["source"] == "gold" for row in rows)
    if len(eval_ids) != expected:
        raise ValueError("Sebagian gold tidak masuk fold evaluasi.")
    return folds


def fold_identity(model_name, number, silver, gold, config, manifest_hash):
    return fingerprint(
        {
            "model": model_name,
            "fold": number,
            "train_ids": [(row["split"], row["review_id"]) for row in silver],
            "eval_ids": [(row["split"], row["review_id"]) for row in gold],
            "config": config,
            "manifest_sha256": manifest_hash,
        }
    )


def fold_result(number, silver, gold, train_hotels, eval_hotels, identity, metrics):
    return {
        "fold": number,
        "identity": identity,
        "train_silver_rows": len(silver),
        "eval_gold_rows": len(gold),
        "train_hotels": train_hotels,
        "eval_hotels": eval_hotels,
        "eval_validation_rows": sum(row["split"] == "val" for row in gold),
        "eval_test_rows": sum(row["split"] == "test" for row in gold),
        "train_silver_by_rating": dict(
            sorted(Counter(row["rating"] for row in silver).items())
        ),
        "eval_gold_by_rating": dict(
            sorted(Counter(row["rating"] for row in gold).items())
        ),
        "mean_macro_f1": metrics["mean_macro_f1"],
        "per_aspect_macro_f1": {
            aspect.name: metrics["per_aspect"][aspect.name]["macro_f1"]
            for aspect in Aspect
        },
    }


def run_baseline_fold(task):
    """Fit vectorizer dan tujuh LR ulang dari nol pada silver fold ini saja."""
    import warnings

    import numpy as np
    from sklearn.exceptions import ConvergenceWarning
    from sklearn.feature_extraction.text import TfidfVectorizer

    from ml.inference import format_predictions
    from ml.train_baseline import fit_heads

    number, silver, gold, train_hotels, eval_hotels, identity, config, path = task
    vectorizer = TfidfVectorizer(
        preprocessor=identity_text,
        token_pattern=r"(?u)\b\w+\b",
        ngram_range=tuple(config["ngram"]),
        min_df=config["min_df"],
        max_features=config["max_features"],
    )
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        train_x = vectorizer.fit_transform(row["cv_text"] for row in silver)
        eval_x = vectorizer.transform(row["cv_text"] for row in gold)
        targets = np.asarray([row["targets"] for row in silver])
        _, labels = fit_heads(
            train_x,
            targets,
            eval_x,
            {
                "C": config["C"],
                "class_weight": config["class_weight"],
                "random_state": config["seed"],
                "max_iter": config["max_iter"],
            },
        )
    metrics = evaluate_predictions(
        [row["targets"] for row in gold], format_predictions(labels, "baseline-cv")
    )
    result = fold_result(
        number, silver, gold, train_hotels, eval_hotels, identity, metrics
    )
    write_json(path, result)
    return result


def run_indobert_fold(task, device, checkpoint_dir, resume, artifact_dir):
    """Fine-tune checkpoint awal, simpan state setiap epoch, lalu nilai gold."""
    import torch
    from transformers import BertModel, BertTokenizerFast, set_seed

    from ml.checkpointing import latest_epoch, restore_epoch, save_epoch
    from ml.indobert_grid import encode, train_epoch, validate
    from ml.train_indobert import AspectClassifier, verify_checkpoint

    number, silver, gold, train_hotels, eval_hotels, identity, config, path = task
    verify_checkpoint(config, checkpoint_dir)
    tokenizer = BertTokenizerFast.from_pretrained(checkpoint_dir, local_files_only=True)
    x = encode(tokenizer, silver, config["max_length"])
    v = encode(tokenizer, gold, config["max_length"])
    targets = [row["targets"] for row in silver]
    set_seed(config["seed"] + number)
    rng = random.Random(config["seed"] + number)
    encoder = BertModel.from_pretrained(checkpoint_dir, local_files_only=True)
    model = AspectClassifier(encoder, config["dropout"]).to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=config["cv_learning_rate"],
        weight_decay=config["weight_decay"],
    )
    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda _: 1.0)
    directory = artifact_dir / "indobert" / f"fold-{number}"
    last_epoch, latest = latest_epoch(directory)
    if latest is not None and not resume:
        raise ValueError(
            f"Fold {number} punya checkpoint; jalankan ulang dengan --resume."
        )
    if latest is not None:
        last_epoch, _ = restore_epoch(
            latest, model, optimizer, scheduler, identity, rng, device
        )
    for epoch in range(last_epoch + 1, config["max_epochs"] + 1):
        train_epoch(
            model,
            tokenizer,
            x,
            targets,
            optimizer,
            config["effective_batch_size"],
            config["cv_microbatch"],
            device,
            rng,
        )
        scheduler.step()
        save_epoch(
            directory / f"epoch-{epoch}.pt",
            model,
            optimizer,
            scheduler,
            epoch,
            identity,
            {},
            rng,
        )
    metrics = validate(
        model,
        tokenizer,
        v,
        [row["targets"] for row in gold],
        config["cv_microbatch"],
        device,
    )
    result = fold_result(
        number, silver, gold, train_hotels, eval_hotels, identity, metrics
    )
    write_json(path, result)
    return result


def summarize(model_name, folds, manifest_hash):
    def stats(values):
        return {"mean": mean(values), "std_sample": stdev(values)}

    return {
        "protocol": "post-freeze hotel-disjoint StratifiedGroupKFold; no tuning/selection",
        "interpretation_limit": (
            "The frozen model configuration was selected using the original validation gold. "
            "Because these CV folds evaluate original validation plus test gold, this is a "
            "supplementary post-selection check, not an unbiased independent model-selection estimate."
        ),
        "model": model_name,
        "fold_count": FOLDS,
        "seed": SEED,
        "manifest_sha256": manifest_hash,
        "source_strata": "silver/gold + rating",
        "train_source": "silver only",
        "eval_source": "gold only (original val + test)",
        "folds": folds,
        "overall": stats([fold["mean_macro_f1"] for fold in folds]),
        "per_aspect": {
            aspect.name: stats(
                [fold["per_aspect_macro_f1"][aspect.name] for fold in folds]
            )
            for aspect in Aspect
        },
    }


def write_report(model_name, report):
    directory = Path("reports/experiments")
    write_json(directory / f"cv_group_kfold_{model_name}.json", report)
    lines = [
        f"# Group K-Fold CV — {model_name}",
        "",
        "Eksperimen tambahan pasca-freeze; gold validation + test dipakai hanya untuk evaluasi fold, bukan tuning atau pemilihan ulang model. Hotel yang sama tidak melintasi train dan evaluasi fold.",
        "",
        "**Batas interpretasi:** konfigurasi model sebelumnya dipilih memakai validation gold. Karena CV ini mengevaluasi ulang validation gold bersama test gold, hasilnya adalah pemeriksaan tambahan pasca-pemilihan, bukan estimasi independen untuk memilih model.",
        "",
        f"Manifest SHA-256: `{report['manifest_sha256']}`. K=5, seed=42, strata sumber label (silver/gold) + rating. Simpangan baku memakai rumus sampel (n−1).",
        "",
        "| Fold | Train silver | Eval gold | Hotel train | Hotel eval | Mean macro-F1 |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for fold in report["folds"]:
        lines.append(
            f"| {fold['fold']} | {fold['train_silver_rows']} | {fold['eval_gold_rows']} | {fold['train_hotels']} | {fold['eval_hotels']} | {fold['mean_macro_f1']:.4f} |"
        )
    overall = report["overall"]
    lines.extend(
        [
            "",
            f"Rata-rata lima fold: **{overall['mean']:.4f} ± {overall['std_sample']:.4f}**.",
            "",
            "| Aspek | Mean macro-F1 | Std sampel |",
            "|---|---:|---:|",
        ]
    )
    for aspect, values in report["per_aspect"].items():
        lines.append(
            f"| {aspect} | {values['mean']:.4f} | {values['std_sample']:.4f} |"
        )
    lines.append("")
    (directory / f"cv_group_kfold_{model_name}.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, choices=("baseline", "indobert"))
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--device", choices=("cuda", "cpu"), default="cpu")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--microbatch", type=int, default=2)
    parser.add_argument("--manifest", type=Path, default=Path("data/manifests/v1.json"))
    parser.add_argument("--data-dir", type=Path, default=Path("data/processed/v1"))
    parser.add_argument("--raw-dir", type=Path, default=Path("Datasets"))
    parser.add_argument("--rules", type=Path, default=Path("RULES.md"))
    parser.add_argument(
        "--checkpoint-dir",
        type=Path,
        default=Path("artifacts/models/upstream-indobert-c2cd0b5"),
    )
    args = parser.parse_args(argv)
    if args.jobs < 1 or args.microbatch < 1:
        parser.error("--jobs dan --microbatch harus positif.")
    if args.model == "baseline" and args.device != "cpu":
        parser.error("Baseline scikit-learn hanya memakai --device cpu.")
    if args.model == "indobert" and args.jobs != 1:
        parser.error("IndoBERT CV memakai --jobs 1 agar fold tidak berebut RAM/GPU.")
    rows = load_joined_rows(args.manifest, args.data_dir, args.raw_dir, args.rules)
    folds = make_folds(rows)
    manifest_hash = hashlib.sha256(args.manifest.read_bytes()).hexdigest()
    if args.model == "baseline":
        selected = json.loads(
            Path("reports/experiments/baseline-validation.json").read_text(
                encoding="utf-8"
            )
        )["selected"]
        base = json.loads(Path("ml/configs/baseline.json").read_text())
        config = {
            **selected,
            "min_df": base["min_df"],
            "max_features": base["max_features"],
            "seed": base["seed"],
        }
    else:
        import torch

        if args.device == "cuda" and not torch.cuda.is_available():
            parser.error("CUDA tidak tersedia.")
        config = json.loads(Path("ml/configs/indobert.json").read_text())
        if args.microbatch > config["effective_batch_size"]:
            parser.error("--microbatch melebihi effective batch size.")
        config["cv_microbatch"] = args.microbatch
        config["cv_learning_rate"] = (
            3e-5  # dibekukan dari M4.2, bukan dipilih lewat fold gold
        )
    artifact_dir = Path("artifacts/cv")
    result_dir = artifact_dir / args.model
    tasks, results = [], {}
    for number, silver, gold, train_hotels, eval_hotels in folds:
        identity = fold_identity(
            args.model, number, silver, gold, config, manifest_hash
        )
        path = result_dir / f"fold-{number}.json"
        if path.exists():
            previous = json.loads(path.read_text(encoding="utf-8"))
            if previous.get("identity") != identity:
                raise ValueError(
                    f"Fold {number} lama tidak cocok; gunakan artefak baru."
                )
            results[number] = previous
            print(f"fold {number}: hasil tersimpan, dilewati", flush=True)
            continue
        tasks.append(
            (number, silver, gold, train_hotels, eval_hotels, identity, config, path)
        )
    if args.model == "baseline":
        if tasks:
            prepare_baseline_texts(rows, config, manifest_hash, args.jobs, artifact_dir)
        if args.jobs == 1:
            for task in tasks:
                result = run_baseline_fold(task)
                results[result["fold"]] = result
                print(
                    f"fold {result['fold']}: {result['mean_macro_f1']:.4f}", flush=True
                )
        else:
            with ProcessPoolExecutor(max_workers=args.jobs) as pool:
                futures = [pool.submit(run_baseline_fold, task) for task in tasks]
                for future in as_completed(futures):
                    result = future.result()
                    results[result["fold"]] = result
                    print(
                        f"fold {result['fold']}: {result['mean_macro_f1']:.4f}",
                        flush=True,
                    )
    else:
        for task in tasks:
            result = run_indobert_fold(
                task, args.device, args.checkpoint_dir, args.resume, artifact_dir
            )
            results[result["fold"]] = result
            print(f"fold {result['fold']}: {result['mean_macro_f1']:.4f}", flush=True)
    report = summarize(
        args.model, [results[i] for i in range(1, FOLDS + 1)], manifest_hash
    )
    write_report(args.model, report)
    print(f"report: reports/experiments/cv_group_kfold_{args.model}.json")


if __name__ == "__main__":
    main()
