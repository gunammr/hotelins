"""Dataset QA and reproducible split export; never trains or approves a model."""

import argparse
import hashlib
import json
import sys
import unicodedata
from pathlib import Path

from ml.schema import SCHEMA_VERSION, Aspect, Polarity

SPLITS = {
    "train": "train_silver.jsonl",
    "val": "val_gold.jsonl",
    "test": "test_gold.jsonl",
}
EXPECTED_COUNTS = {"train": 2480, "val": 100, "test": 400}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize(text: str) -> str:
    """Leakage key only: preserve punctuation and negation."""
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def read_contract(path: Path) -> tuple[set[str], set[str]]:
    path.read_text(encoding="utf-8")  # Require the policy document for provenance.
    return {item.value for item in Aspect}, {
        item.name for item in Polarity if item != Polarity.TIDAK_DISEBUT
    }


def text_hash(path: Path) -> str:
    """Portable code/policy fingerprint; raw dataset hashes remain byte-exact."""
    return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def load_rows(path: Path, aspects: set[str], polarities: set[str]) -> list[dict]:
    rows = []
    ids = set()
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            where = f"{path.name}:{line_number}"
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{where}: JSON tidak valid") from exc
            if not isinstance(row, dict):
                raise ValueError(f"{where}: record harus object")
            for key in ("review_id", "corpus_review_id"):
                if type(row.get(key)) is not int or row[key] < 0:
                    raise ValueError(f"{where}: {key} harus integer nonnegatif")
            if row["review_id"] in ids:
                raise ValueError(f"{where}: review_id duplikat")
            ids.add(row["review_id"])
            for key in ("text", "hotel", "city"):
                if not isinstance(row.get(key), str) or not normalize(row[key]):
                    raise ValueError(f"{where}: {key} kosong/tidak valid")
            if type(row.get("rating")) is not int or not 1 <= row["rating"] <= 5:
                raise ValueError(f"{where}: rating harus integer 1–5")
            if type(row.get("verified")) is not bool:
                raise ValueError(f"{where}: verified harus boolean")
            labels = row.get("labels")
            if not isinstance(labels, list):
                raise ValueError(f"{where}: labels harus list (boleh kosong)")
            seen = set()
            for label in labels:
                if not isinstance(label, dict):
                    raise ValueError(f"{where}: label harus object")
                aspect, polarity = label.get("aspect"), label.get("polarity")
                if (
                    not isinstance(aspect, str)
                    or aspect not in aspects
                    or aspect in seen
                ):
                    raise ValueError(f"{where}: aspek asing/duplikat")
                if not isinstance(polarity, str) or polarity not in polarities:
                    raise ValueError(f"{where}: polaritas sumber tidak valid")
                seen.add(aspect)
            rows.append(row)
    return rows


def clean_plan(splits: dict[str, list[dict]]) -> dict:
    gold = {}
    for split in ("val", "test"):
        for row in splits[split]:
            gold.setdefault(normalize(row["text"]), []).append(
                {"split": split, "review_id": row["review_id"]}
            )
    conflicts = [refs for refs in gold.values() if len(refs) > 1]
    kept, exclusions, seen = [], [], {}
    for row in sorted(splits["train"], key=lambda row: row["review_id"]):
        key = normalize(row["text"])
        if key in gold:
            exclusions.append(
                {
                    "review_id": row["review_id"],
                    "reason": "gold_overlap",
                    "matches": gold[key],
                }
            )
        elif key in seen:
            exclusions.append(
                {
                    "review_id": row["review_id"],
                    "reason": "train_duplicate",
                    "kept_review_id": seen[key],
                }
            )
        else:
            seen[key] = row["review_id"]
            kept.append(row["review_id"])
    return {
        "retained_train_ids": kept,
        "retained_train_count": len(kept),
        "exclusions": exclusions,
        "gold_conflicts": conflicts,
    }


def audit(raw_dir: Path, rules: Path) -> dict:
    aspects, polarities = read_contract(rules)
    sources, splits, issues = {}, {}, []
    for split, filename in SPLITS.items():
        path = raw_dir / filename
        before = sha256(path)
        rows = load_rows(path, aspects, polarities)
        if sha256(path) != before:
            raise ValueError(f"Sumber berubah saat dibaca: {filename}")
        splits[split] = rows
        sources[split] = {
            "file": filename,
            "sha256": before,
            "bytes": path.stat().st_size,
            "records": len(rows),
            "empty_labels": sum(not row["labels"] for row in rows),
        }
        if len(rows) != EXPECTED_COUNTS[split]:
            issues.append(
                f"{split}: expected {EXPECTED_COUNTS[split]}, found {len(rows)}"
            )
        if split in ("val", "test") and any(
            row["verified"] is not True for row in rows
        ):
            issues.append(f"{split}: gold berisi record belum verified")
    plan = clean_plan(splits)
    if plan["gold_conflicts"]:
        issues.append(
            "Gold memiliki teks normalized duplikat; protokol harus ditinjau."
        )
    return {
        "manifest_version": "1.0-draft",
        "status": "qa_failed" if issues else "qa_passed_pending_review",
        "training_ready": False,
        "contract_source": "ml.schema",
        "schema_version": SCHEMA_VERSION,
        "aspect_order": [item.name for item in Aspect],
        "polarity_ids": {item.name: item.value for item in Polarity},
        "contract_sha256": text_hash(Path(__file__).with_name("schema.py")),
        "rules_sha256": text_hash(rules),
        "normalization": "NFKC + casefold + collapse whitespace; preserve punctuation",
        "sources": sources,
        "plan": plan,
        "issues": issues,
        "outputs": [],
        "limitations": [
            "Belum direview A2 dan belum disetujui untuk training",
            "Near-duplicate belum diperiksa",
            "Lisensi/izin distribusi belum diverifikasi",
            "dataset_merged tidak dipakai",
        ],
    }


def prepare_outputs(report: dict, raw_dir: Path, rules: Path) -> dict[str, bytes]:
    """Expand annotations via F2; preserve source text and all gold records."""
    if report["issues"]:
        raise ValueError("QA gagal; processed data tidak boleh diterbitkan.")
    aspects, polarities = read_contract(rules)
    retained = set(report["plan"]["retained_train_ids"])
    payloads = {}
    for split, source in report["sources"].items():
        path = raw_dir / source["file"]
        rows = load_rows(path, aspects, polarities)
        if sha256(path) != source["sha256"]:
            raise ValueError("Sumber berubah selama ekspor.")
        records = []
        for row in rows:
            if split == "train" and row["review_id"] not in retained:
                continue
            labels = {
                label["aspect"]: Polarity[label["polarity"]] for label in row["labels"]
            }
            records.append(
                {
                    "review_id": row["review_id"],
                    "corpus_review_id": row["corpus_review_id"],
                    "text": row["text"],
                    "targets": [
                        labels.get(aspect.value, Polarity.TIDAK_DISEBUT).value
                        for aspect in Aspect
                    ],
                }
            )
        content = "".join(
            json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
            for row in records
        ).encode("utf-8")
        filename = f"{split}.jsonl"
        payloads[filename] = content
        report["outputs"].append(
            {
                "split": split,
                "file": filename,
                "records": len(records),
                "bytes": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
            }
        )
    report["manifest_version"] = "1.0"
    report["status"] = "exported_pending_review"
    report["output_schema"] = (
        "review_id, corpus_review_id, text, targets (F2 aspect_order; integer polarity_ids)"
    )
    report["generator_sha256"] = text_hash(Path(__file__))
    return payloads


def verify_manifest(
    manifest: Path, raw_dir: Path, rules: Path, out_dir: Path | None = None
) -> dict:
    """Recompute QA; reject stale, incomplete, or edited manifests."""
    stored = json.loads(manifest.read_text(encoding="utf-8"))
    current = audit(raw_dir, rules)
    if out_dir is not None:
        for name, content in prepare_outputs(current, raw_dir, rules).items():
            if (out_dir / name).read_bytes() != content:
                raise ValueError(f"Output {name} tidak cocok dengan sumber/kontrak.")
    if stored != current:
        raise ValueError(
            "Manifest tidak cocok dengan sumber/kontrak atau hasil QA terbaru; "
            "buat ulang dan minta review, jangan memakai manifest lama."
        )
    return current


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="M1.1 QA dan ekspor deterministik; review A2 wajib sebelum training."
    )
    parser.add_argument("--raw-dir", type=Path, default=Path("Datasets"))
    parser.add_argument("--rules", type=Path, default=Path("RULES.md"))
    parser.add_argument(
        "--out-dir",
        type=Path,
        help="Ekspor train/val/test dengan tujuh target F2 (lokal, jangan commit).",
    )
    parser.add_argument(
        "--manifest", type=Path, default=Path("data/manifests/v1.draft.json")
    )
    parser.add_argument(
        "--verify-manifest",
        action="store_true",
        help="Periksa manifest yang sudah ada tanpa menulis file.",
    )
    args = parser.parse_args(argv)
    try:
        target = args.manifest.resolve()
        if (
            target.is_relative_to(args.raw_dir.resolve())
            or target == args.rules.resolve()
            or target.suffix != ".json"
        ):
            raise ValueError("Manifest tidak boleh menimpa sumber atau kontrak.")
        if args.out_dir is not None:
            out = args.out_dir.resolve()
            raw = args.raw_dir.resolve()
            if (
                out.is_relative_to(raw)
                or raw.is_relative_to(out)
                or args.rules.resolve().is_relative_to(out)
            ):
                raise ValueError(
                    "Output directory harus terpisah dari sumber dan kontrak."
                )
            if target.is_relative_to(out):
                raise ValueError("Simpan manifest terpisah dari processed data.")
        if args.verify_manifest:
            report = verify_manifest(target, args.raw_dir, args.rules, args.out_dir)
        else:
            report = audit(args.raw_dir, args.rules)
            if args.out_dir is not None:
                payloads = prepare_outputs(report, args.raw_dir, args.rules)
                for name, content in payloads.items():
                    destination = args.out_dir / name
                    if destination.exists() and destination.read_bytes() != content:
                        raise ValueError(
                            f"Output {name} sudah ada dengan isi berbeda; gunakan directory versi baru."
                        )
                args.out_dir.mkdir(parents=True, exist_ok=True)
                for name, content in payloads.items():
                    (args.out_dir / name).write_bytes(content)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        print(
            json.dumps(
                {
                    "status": report["status"],
                    "training_ready": False,
                    "retained_train_count": report["plan"]["retained_train_count"],
                    "exclusions": report["plan"]["exclusions"],
                    "issues": report["issues"],
                },
                ensure_ascii=False,
            )
        )
        return 1 if report["issues"] else 0
    except (OSError, ValueError) as exc:
        print(f"QA gagal: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
