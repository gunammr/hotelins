"""Grid M2.3. Jalankan dari root repo dengan python -m ml.indobert_grid."""

import argparse
import hashlib
import json
import platform
import random
import subprocess
import time
from pathlib import Path

import torch
from safetensors.torch import load_model, save_model
from transformers import BertConfig, BertModel, BertTokenizerFast, set_seed

from ml.checkpointing import restore_epoch, save_epoch
from ml.data import verify_manifest
from ml.evaluate import evaluate_predictions, load_split
from ml.preprocessing import normalize_text
from ml.schema import SCHEMA_VERSION, Aspect, Polarity
from ml.train_indobert import AspectClassifier, verify_checkpoint


def encode(tokenizer, rows, limit):
    return tokenizer(
        [normalize_text(row["text"]) for row in rows],
        truncation=True,
        max_length=limit,
        padding=False,
    )["input_ids"]


def inputs(tokenizer, ids, device):
    return tokenizer.pad({"input_ids": ids}, padding=True, return_tensors="pt").to(
        device
    )


@torch.inference_mode()
def validate(model, tokenizer, ids, targets, micro, device):
    model.eval()
    predictions = []
    for start in range(0, len(ids), micro):
        logits = model(inputs(tokenizer, ids[start : start + micro], device))
        for row in logits.argmax(-1).tolist():
            predictions.append(
                {
                    "schema_version": SCHEMA_VERSION,
                    "model_version": "indobert-m23",
                    "aspects": [
                        {"aspect": a.name, "polarity": Polarity(y).name}
                        for a, y in zip(Aspect, row, strict=True)
                    ],
                }
            )
    return evaluate_predictions(targets, predictions)


def train_epoch(
    model, tokenizer, ids, targets, optimizer, batch_size, micro, device, rng
):
    model.train()
    order = list(range(len(ids)))
    rng.shuffle(order)
    total = 0.0
    for start in range(0, len(order), batch_size):
        group = order[start : start + batch_size]
        optimizer.zero_grad(set_to_none=True)
        for offset in range(0, len(group), micro):
            ix = group[offset : offset + micro]
            logits = model(inputs(tokenizer, [ids[i] for i in ix], device))
            truth = torch.tensor([targets[i] for i in ix], device=device)
            loss = torch.nn.functional.cross_entropy(logits.transpose(1, 2), truth)
            if not torch.isfinite(loss):
                raise ValueError("Loss tidak hingga")
            (loss * (len(ix) / len(group))).backward()
            total += loss.item() * len(ix)
        optimizer.step()
    return total / len(ids)


def load_bundle(path):
    config = json.loads((path / "experiment.json").read_text())
    tokenizer = BertTokenizerFast.from_pretrained(path, local_files_only=True)
    encoder = BertModel(BertConfig.from_pretrained(path, local_files_only=True))
    model = AspectClassifier(encoder, config["dropout"])
    load_model(model, str(path / "classifier.safetensors"))
    return model.eval(), tokenizer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    parser.add_argument("--microbatch", type=int, default=2)
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Lanjut dari checkpoint epoch lokal terakhir.",
    )
    parser.add_argument(
        "--output", type=Path, default=Path("artifacts/models/m23-run1")
    )
    parser.add_argument(
        "--checkpoint-dir",
        type=Path,
        default=Path("artifacts/models/upstream-indobert-c2cd0b5"),
    )
    parser.add_argument("--data-dir", type=Path, default=Path("data/processed/v1"))
    parser.add_argument("--manifest", type=Path, default=Path("data/manifests/v1.json"))
    parser.add_argument(
        "--commit", help="SHA repo dari host jika Git tidak tersedia di container"
    )
    args = parser.parse_args()
    commit = (
        args.commit
        or subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    )
    config = json.loads(Path("ml/configs/indobert.json").read_text())
    batch = config["effective_batch_size"]
    if not 1 <= args.microbatch <= batch:
        parser.error("microbatch harus 1 sampai 16")
    if args.device == "cuda" and not torch.cuda.is_available():
        parser.error("CUDA tidak tersedia di environment Python ini.")
    verify_manifest(args.manifest, Path("Datasets"), Path("RULES.md"), args.data_dir)
    verify_checkpoint(config, args.checkpoint_dir)
    tokenizer = BertTokenizerFast.from_pretrained(
        args.checkpoint_dir, local_files_only=True
    )
    train, val = [load_split(args.manifest, args.data_dir, s) for s in ("train", "val")]
    x, v = [encode(tokenizer, rows, config["max_length"]) for rows in (train, val)]
    y, gold = [[r["targets"] for r in rows] for rows in (train, val)]
    resume_dir = Path("artifacts/cv/indobert_grid") / args.output.name
    checkpoints = []
    for path in resume_dir.glob("lr-*-epoch-*.pt"):
        parts = path.stem.split("-")
        if len(parts) == 4 and parts[1].isdecimal() and parts[3].isdecimal():
            checkpoints.append((int(parts[1]), int(parts[3]), path))
    latest = max(checkpoints, default=None)
    if args.resume:
        if latest is None or not args.output.is_dir():
            parser.error(
                "--resume membutuhkan output dan checkpoint epoch yang sudah ada."
            )
    elif latest is not None:
        parser.error("Checkpoint lama tersedia; gunakan --resume atau output baru.")
    else:
        args.output.mkdir(parents=True, exist_ok=False)
    bundle = args.output / "selected"
    if not args.resume:
        bundle.mkdir()
        tokenizer.save_pretrained(bundle)
        (bundle / "experiment.json").write_text(json.dumps(config, indent=2))
    started = time.monotonic()
    best = -1
    elapsed_prior = 0.0
    identity = {
        "config_sha256": hashlib.sha256(
            Path("ml/configs/indobert.json").read_bytes()
        ).hexdigest(),
        "manifest_sha256": hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
        "checkpoint_weights_sha256": config["weights_sha256"],
        "microbatch": args.microbatch,
        "device": args.device,
    }
    for lr_index, lr in enumerate(config["learning_rates"]):
        if latest is not None and lr_index < latest[0]:
            continue
        set_seed(config["seed"])
        rng = random.Random(config["seed"])
        encoder = BertModel.from_pretrained(args.checkpoint_dir, local_files_only=True)
        model = AspectClassifier(encoder, config["dropout"]).to(args.device)
        optimizer = torch.optim.AdamW(
            model.parameters(), lr=lr, weight_decay=config["weight_decay"]
        )
        # Faktor konstan mempertahankan learning rate eksperimen lama.
        scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda _: 1.0)
        local_best, stale = -1, 0
        first_epoch = 1
        if latest is not None and lr_index == latest[0]:
            last_epoch, state = restore_epoch(
                latest[2], model, optimizer, scheduler, identity, rng, args.device
            )
            first_epoch = last_epoch + 1
            best = state["best"]
            chosen = state["chosen"]
            selected_metrics = state["selected_metrics"]
            local_best = state["local_best"]
            stale = state["stale"]
            elapsed_prior = state["elapsed_seconds"]
            if not (bundle / "classifier.safetensors").is_file():
                raise ValueError("Bundle selected hilang saat resume.")
        for epoch in range(first_epoch, config["max_epochs"] + 1):
            if stale >= config["patience"]:
                break
            loss = train_epoch(
                model,
                tokenizer,
                x,
                y,
                optimizer,
                batch,
                args.microbatch,
                args.device,
                rng,
            )
            scheduler.step()
            metrics = validate(model, tokenizer, v, gold, args.microbatch, args.device)
            score = metrics["mean_macro_f1"]
            entry = dict(lr=lr, epoch=epoch, loss=loss, mean_macro_f1=score)
            with (args.output / "epochs.jsonl").open("a") as log:
                print(json.dumps(entry), file=log)
            print(entry, flush=True)
            if score > best:
                best = score
                chosen = entry
                encoder.config.save_pretrained(bundle)
                save_model(model, str(bundle / "classifier.safetensors"))
                selected_metrics = metrics
            if score > local_best:
                local_best, stale = score, 0
            else:
                stale += 1
            save_epoch(
                resume_dir / f"lr-{lr_index}-epoch-{epoch}.pt",
                model,
                optimizer,
                scheduler,
                epoch,
                identity,
                {
                    "best": best,
                    "chosen": chosen,
                    "selected_metrics": selected_metrics,
                    "local_best": local_best,
                    "stale": stale,
                    "elapsed_seconds": elapsed_prior + time.monotonic() - started,
                },
                rng,
            )
        del model, optimizer, scheduler, encoder
    restored, tokenizer = load_bundle(bundle)
    verified = validate(
        restored.to(args.device),
        tokenizer,
        encode(tokenizer, val, config["max_length"]),
        gold,
        args.microbatch,
        args.device,
    )
    if verified != selected_metrics:
        raise RuntimeError("Metrik reload offline berbeda.")
    import transformers

    report = dict(
        selected=chosen,
        validation=verified,
        config=config,
        microbatch=args.microbatch,
        device=args.device,
        hardware=torch.cuda.get_device_name()
        if args.device == "cuda"
        else platform.machine(),
        peak_gpu_bytes=torch.cuda.max_memory_allocated()
        if args.device == "cuda"
        else None,
        elapsed_seconds=elapsed_prior + time.monotonic() - started,
        python=platform.python_version(),
        torch=torch.__version__,
        transformers=transformers.__version__,
        commit=commit,
        manifest_sha256=hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
    )
    (args.output / "summary.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
