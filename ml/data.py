"""Read-only dataset QA for M1.1; no training or model preprocessing.

Until F2 lands, raw-label names are read from RULES.md, not a second enum.
The resulting manifest is explicitly provisional and cannot authorize training.
"""

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path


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
    text = path.read_text(encoding="utf-8")
    aspects = set(re.findall(r"^\| `[A-Z_]+` \| ([^|]+?) \| [0-6] \|$", text, re.M))
    match = re.search(r"Kelas kanonik berurutan: ([^\n]+)", text)
    if len(aspects) != 7 or not match:
        raise ValueError("Kontrak RULES tidak dapat dibaca; tunggu/periksa F2.")
    classes = set(re.findall(r"`([A-Z_]+)=[0-3]`", match[1]))
    if len(classes) != 4 or "TIDAK_DISEBUT" not in classes:
        raise ValueError("Kontrak empat kelas tidak valid.")
    return aspects, classes - {"TIDAK_DISEBUT"}


def load_rows(path: Path, aspects: set[str], polarities: set[str]) -> list[dict]:
    rows = []
    ids = set()
    for line_number, line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), 1
    ):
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
            if not isinstance(aspect, str) or aspect not in aspects or aspect in seen:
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
        "status": "qa_failed" if issues else "qa_passed_pending_f2_review",
        "training_ready": False,
        "contract_source": "RULES.md (sementara; integrasi enum F2 belum tersedia)",
        "contract_sha256": sha256(rules),
        "normalization": "NFKC + casefold + collapse whitespace; preserve punctuation",
        "sources": sources,
        "plan": plan,
        "issues": issues,
        "outputs": [],
        "limitations": [
            "Belum memakai enum F2 atau direview A2",
            "Tidak menulis processed data atau memperluas label",
            "Near-duplicate belum diperiksa",
            "Lisensi/izin distribusi belum diverifikasi",
            "dataset_merged tidak dipakai",
        ],
    }


def verify_manifest(manifest: Path, raw_dir: Path, rules: Path) -> dict:
    """Recompute QA; reject stale, incomplete, or edited manifests."""
    stored = json.loads(manifest.read_text(encoding="utf-8"))
    current = audit(raw_dir, rules)
    if stored != current:
        raise ValueError(
            "Manifest tidak cocok dengan sumber/kontrak atau hasil QA terbaru; "
            "buat ulang dan minta review, jangan memakai manifest lama."
        )
    return current


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="M1.1 QA read-only; draft manifest, bukan pipeline training."
    )
    parser.add_argument("--raw-dir", type=Path, default=Path("Datasets"))
    parser.add_argument("--rules", type=Path, default=Path("RULES.md"))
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
        ):
            raise ValueError("Manifest tidak boleh menimpa sumber atau kontrak.")
        if args.verify_manifest:
            report = verify_manifest(target, args.raw_dir, args.rules)
        else:
            report = audit(args.raw_dir, args.rules)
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
