# QA dataset dan ekspor M1.1

Pemilik A1 Guna (`gunammr`), reviewer A2 Agung (`Turziiee`). Python 3.12,
standard library, kontrak enum dari `ml/schema.py` (F2).

```powershell
python -m unittest discover -s ml/tests -p "test_*.py" -v
python -m ml.data --help
python -m ml.data --raw-dir Datasets --out-dir data/processed/v1 --manifest data/manifests/v1.json
python -m ml.data --raw-dir Datasets --out-dir data/processed/v1 --manifest data/manifests/v1.json --verify-manifest
```

Untuk QA tanpa output, hilangkan `--out-dir` dan gunakan `--manifest data/manifests/v1.draft.json`.
Draft lama sebelum F2 perlu dibuat ulang; jangan mengedit hash manual.

## Kontrak output untuk A2

Tiga file lokal: `train.jsonl`, `val.jsonl`, `test.jsonl`. Record memuat `review_id`,
`corpus_review_id`, `text` asli, dan tujuh integer `targets`. Urutan mengikuti
`Aspect`; nilai mengikuti `Polarity` F2. Aspek tidak disebut memakai TIDAK_DISEBUT,
bukan netral. Rating/hotel/city tidak diekspor sebagai fitur. Gold mempertahankan
semua record dan urutan sumber. Train membuang overlap gold lalu deduplikasi internal
memilih ID terkecil. Teks sumber tidak dinormalisasi dalam output.

Manifest memuat hashes sumber byte-exact, hashes output, exclusions, urutan aspek,
mapping kelas dan fingerprints kode/kontrak. Fingerprints kode/aturan memakai
newline ternormalisasi; hashes raw/output tetap byte-exact. Output UTF-8/LF.
`--verify-manifest` tidak menulis file, menghitung ulang dan menolak manifest/output
berubah atau hilang. Ekspor ulang identik diperbolehkan; output berbeda tidak ditimpa.
Gunakan folder versi baru setelah perubahan disetujui.

## Gate review

`v1.json` adalah artefak ekspor format final, bukan approval training:
`status=exported_pending_review`, `training_ready=false`. A2 memeriksa kontrak,
exclusions, hashes dan reproduksi; review/merge wajib sebelum training. Jangan
mengubah flag manual untuk melewati gate. Catat approval pada PR beserta commit dan
hash manifest yang diperiksa. Raw/processed tidak masuk Git; sumber dan batas
penggunaan pada `docs/dataset-provenance.md`.

## Tanpa Python lokal

Container sementara ini alat QA, bukan perubahan Compose A5:

```powershell
docker run --rm --mount "type=bind,source=${PWD},target=/work" --mount "type=bind,source=${PWD}/Datasets,target=/work/Datasets,readonly" -w /work -e PYTHONDONTWRITEBYTECODE=1 python:3.12-slim python -m ml.data --out-dir data/processed/v1 --manifest data/manifests/v1.json --verify-manifest
```
