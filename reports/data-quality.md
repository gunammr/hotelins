# Laporan kualitas data HOTELINS

Status: laporan awal M1.2, menunggu review A2. Manifest tetap `exported_pending_review`; `training_ready=false`. Sprint 0/G0 belum ditutup.

## Cakupan dan reproduksibilitas

QA memakai hanya `Datasets/train_silver.jsonl`, `val_gold.jsonl`, dan `test_gold.jsonl`. `dataset_merged.jsonl` tidak dibaca atau digunakan. Berkas raw tetap lokal dan diabaikan Git; tidak ada teks ulasan yang disalin ke laporan ini.

Perintah berikut dijalankan pada 29 November 2026. Keduanya berhasil dengan exit code 0:

```powershell
.\.venv\Scripts\python.exe -B -m ml.data --raw-dir Datasets --rules RULES.md --out-dir data/processed --manifest data/manifests/v1.json
.\.venv\Scripts\python.exe -B -m ml.data --raw-dir Datasets --rules RULES.md --out-dir data/processed --manifest data/manifests/v1.json --verify-manifest
```

Manifest yang dilacak cocok dengan hasil ekspor, termasuk hash output dan fingerprint generator. Hash SHA-256 ketiga file raw sama sebelum dan sesudah QA. Hasil tetap `training_ready=false`; tidak ada training atau evaluasi model.

## Ringkasan split

| Split | Sumber | Output bersih | Verified | Baris tanpa nilai wajib | `labels` kosong | Label eksplisit |
|---|---:|---:|---:|---:|---:|---:|
| Train silver | 2.480 | 2.478 | 0 true / 2.480 false | 0 | 0 | 7.338 |
| Validation gold | 100 | 100 | 100 true / 0 false | 0 | 1 | 296 |
| Test gold | 400 | 400 | 400 true / 0 false | 0 | 0 | 1.210 |

Nilai `TIDAK_DISEBUT` pada tabel berikut berarti aspek tidak memiliki label eksplisit dan diperluas saat ekspor. Distribusi memakai output bersih; validation dan test tidak diubah. Tiap baris berjumlah sama dengan ukuran output split.

## Distribusi target empat kelas

| Split | Aspek | POSITIF | NEGATIF | NETRAL | TIDAK_DISEBUT |
|---|---|---:|---:|---:|---:|
| Train | LOKASI | 658 | 81 | 55 | 1.684 |
| Train | KEBERSIHAN | 354 | 423 | 4 | 1.697 |
| Train | PELAYANAN | 744 | 796 | 24 | 914 |
| Train | KAMAR_FASILITAS | 854 | 1.012 | 59 | 553 |
| Train | HARGA | 373 | 295 | 97 | 1.713 |
| Train | MAKANAN_MINUMAN | 384 | 255 | 64 | 1.775 |
| Train | FASILITAS_PENDUKUNG | 379 | 396 | 29 | 1.674 |
| Validation | LOKASI | 29 | 3 | 2 | 66 |
| Validation | KEBERSIHAN | 19 | 16 | 1 | 64 |
| Validation | PELAYANAN | 30 | 31 | 1 | 38 |
| Validation | KAMAR_FASILITAS | 36 | 34 | 4 | 26 |
| Validation | HARGA | 14 | 12 | 5 | 69 |
| Validation | MAKANAN_MINUMAN | 17 | 7 | 1 | 75 |
| Validation | FASILITAS_PENDUKUNG | 18 | 16 | 0 | 66 |
| Test | LOKASI | 100 | 13 | 9 | 278 |
| Test | KEBERSIHAN | 63 | 115 | 0 | 222 |
| Test | PELAYANAN | 119 | 154 | 4 | 123 |
| Test | KAMAR_FASILITAS | 112 | 176 | 15 | 97 |
| Test | HARGA | 53 | 52 | 9 | 286 |
| Test | MAKANAN_MINUMAN | 52 | 39 | 9 | 300 |
| Test | FASILITAS_PENDUKUNG | 48 | 59 | 9 | 284 |

NETRAL memiliki zero support untuk `FASILITAS_PENDUKUNG` pada validation dan `KEBERSIHAN` pada test. Nilai ini dipertahankan apa adanya; tidak dilakukan oversampling atau perubahan label.

## Missing values dan duplikasi

- Validasi schema tidak menemukan nilai wajib yang hilang/kosong pada ketiga split. Satu baris validation memiliki `labels=[]`; ini bukan missing value, dan ekspornya menghasilkan tujuh target `TIDAK_DISEBUT`.
- Tidak ada `review_id` berulang lintas split. Dua grup teks dengan normalisasi persis sesuai aturan leakage: train 1327 duplikat train 1265, dan train 2039 overlap dengan test 1047. Hanya dua baris train tersebut dikeluarkan; gold tetap utuh. Tidak ada konflik teks normalized antara validation dan test.
- Pemeriksaan kandidat punctuation-only memakai NFKC, casefold, collapse whitespace, lalu mengabaikan karakter Unicode kategori punctuation. Tidak ditemukan grup dengan teks normalized berbeda yang menjadi sama setelah tanda baca diabaikan. Ini hanya penyaringan kandidat, bukan pemeriksaan near-duplicate semantik; near-duplicate semantik belum ditinjau manual dan tidak dinyatakan bersih.

## Atribusi, lisensi, dan batas

Sumber dan catatan lisensi mengikuti [`docs/dataset-provenance.md`](../docs/dataset-provenance.md) serta kontrak dataset di [`RULES.md`](../RULES.md). Metadata Mendeley menyebut CC BY 4.0, tetapi datasheet membedakan lisensi kontribusi penulis dari teks ulasan/nama hotel pihak ketiga. Atribusi diperlukan dan izin redistribusi tambahan belum diklaim; raw tidak boleh dipublikasikan tanpa pemeriksaan izin.

Hasil ini adalah QA split dan label, bukan penilaian mutu anotasi, performa model, atau bukti izin redistribusi. Manifest tetap menunggu review A2 sebelum training diperbolehkan.
