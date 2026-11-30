"""M2.2: satu langkah optimizer IndoBERT pada subset train deterministik."""

import argparse
import hashlib
import json
import platform
import random
import time
from importlib.metadata import version
from pathlib import Path

import torch
from torch import nn
from transformers import BertModel, BertTokenizerFast, set_seed

from ml.evaluate import load_split
from ml.preprocessing import normalize_text
from ml.schema import Aspect, Polarity


class AspectClassifier(nn.Module):
    def __init__(self, encoder, dropout):
        super().__init__()
        self.encoder = encoder
        self.dropout = nn.Dropout(dropout)
        self.heads = nn.ModuleList(
            nn.Linear(encoder.config.hidden_size, len(Polarity)) for _ in Aspect
        )

    def forward(self, inputs):
        cls = self.encoder(**inputs).last_hidden_state[:, 0]
        shared = self.dropout(cls)
        return torch.stack([head(shared) for head in self.heads], dim=1)


def verify_checkpoint(config, checkpoint):
    with (checkpoint / "pytorch_model.bin").open("rb") as weights:
        if (
            hashlib.file_digest(weights, "sha256").hexdigest()
            != config["weights_sha256"]
        ):
            raise ValueError("Checksum bobot berbeda dari revisi checkpoint.")
    for filename, expected in config["git_blobs"].items():
        content = (checkpoint / filename).read_bytes()
        header = f"blob {len(content)}\0".encode()
        if hashlib.sha1(header + content).hexdigest() != expected:
            raise ValueError(f"File checkpoint berbeda dari revisi: {filename}")


def smoke(config, checkpoint, manifest, data_dir, device):
    started = time.monotonic()
    verify_checkpoint(config, checkpoint)
    set_seed(config["seed"])
    tokenizer = BertTokenizerFast.from_pretrained(checkpoint, local_files_only=True)
    truncation = {}
    train_rows = load_split(manifest, data_dir, "train")
    for split in ("train", "val", "test"):
        # Pada gold, hanya ukur panjang input; label tidak dipakai dalam smoke run.
        rows = train_rows if split == "train" else load_split(manifest, data_dir, split)
        texts = [normalize_text(row["text"]) for row in rows]
        lengths = tokenizer(texts, truncation=False, return_length=True, verbose=False)[
            "length"
        ]
        truncated = sum(n > config["max_length"] for n in lengths)
        truncation[split] = dict(
            count=truncated, total=len(rows), rate=truncated / len(rows)
        )

    encoder = BertModel.from_pretrained(checkpoint, local_files_only=True)
    model = AspectClassifier(encoder, config["dropout"]).to(device).train()
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=config["learning_rate"],
        weight_decay=config["weight_decay"],
    )
    batch_size = config["effective_batch_size"]
    microbatch = config["microbatch_size"]
    sample = random.Random(config["seed"]).sample(train_rows, batch_size)
    total_loss = 0.0
    for start in range(0, batch_size, microbatch):
        batch = sample[start : start + microbatch]
        inputs = tokenizer(
            [normalize_text(r["text"]) for r in batch],
            padding=True,
            truncation=True,
            max_length=config["max_length"],
            return_tensors="pt",
        ).to(device)
        targets = torch.tensor([r["targets"] for r in batch], device=device)
        logits = model(inputs)
        loss = nn.functional.cross_entropy(logits.transpose(1, 2), targets)
        if not torch.isfinite(loss):
            raise ValueError("Loss tidak hingga.")
        scaled = loss * (len(batch) / batch_size)
        scaled.backward()
        total_loss += scaled.item()
    optimizer.step()
    return dict(
        task="M2.2",
        seed=config["seed"],
        checkpoint=config["checkpoint"],
        revision=config["revision"],
        device=device,
        python=platform.python_version(),
        torch=version("torch"),
        transformers=version("transformers"),
        train_records=batch_size,
        optimizer_steps=1,
        mean_train_loss=total_loss,
        aspect_heads=len(model.heads),
        classes_per_head=len(Polarity),
        truncation=truncation,
        elapsed_seconds=time.monotonic() - started,
        manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("ml/configs/indobert.json"))
    parser.add_argument(
        "--checkpoint-dir",
        type=Path,
        default=Path("artifacts/models/upstream-indobert-c2cd0b5"),
    )
    parser.add_argument("--manifest", type=Path, default=Path("data/manifests/v1.json"))
    parser.add_argument("--data-dir", type=Path, default=Path("data/processed/v1"))
    parser.add_argument("--device", choices=["cuda", "cpu"], default="cpu")
    args = parser.parse_args()
    report = smoke(
        json.loads(args.config.read_text()),
        args.checkpoint_dir,
        args.manifest,
        args.data_dir,
        args.device,
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
