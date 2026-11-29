# Bukti QA M1.1 — 26 November 2026

Task owner: A1 Guna; implementasi awal dibantu coding agent. Reviewer A2 belum menyetujui. Status sebagian, belum memenuhi DoD final.

## Environment

Python 3.12 dalam container sementara, image `python:3.12-slim`, digest unduhan `sha256:191083cdf6c7bda8c76158983163ead5d5cf7b77cf3033e805bb0f5296f51b4b`. Docker client/server 29.7.2. Mount dataset read-only; tidak membuat Dockerfile/Compose proyek. Python global belum tersedia pada PATH.

## Hasil eksekusi

| Command dalam container | Hasil | Exit |
|---|---|---:|
| `python -m unittest discover -s ml/tests -p test_data.py -v` | 7 test lulus, termasuk subcase schema invalid | 0 |
| `python -m ml.data --help` | Bantuan CLI tersedia | 0 |
| `python -m ml.data` | Draft manifest terbit; tidak ada isu blocking dari pemeriksaan yang tersedia | 0 |

Pesan `QA gagal` pada dua negative tests adalah hasil yang diharapkan: manifest dilarang menimpa raw dan sumber hilang menghasilkan exit 1. Pembacaan format kelas RULES sempat gagal pada run awal; telah diperbaiki dan ditambahkan regression test sebelum run final.

| Split | Jumlah sumber | Hasil |
|---|---:|---|
| Train | 2480 | Rencana mempertahankan 2478 |
| Validation | 100 | Tetap utuh |
| Test | 400 | Tetap utuh; tidak ada evaluasi model |

Exclusions: train 1327 duplikat train 1265; train 2039 overlap test 1047. Tidak ditemukan konflik normalized antar-record gold. Pemeriksaan ulang SHA-256 dengan PowerShell `Get-FileHash` cocok dengan manifest untuk ketiga sumber. Ini bukan pemeriksaan near-duplicate semantik.

## Batas dan tindak lanjut

- F2 belum tersedia: kontrak sementara dibaca dari RULES; `training_ready` tetap false.
- Belum menulis processed data, label expansion, atau manifest v1 final dengan hash output.
- Belum ada training, metrik model, UAT, ataupun klaim kelulusan Sprint 0.
- CI proyek masih menunggu F1. Hasil Ruff lokal terbaru tercatat di bawah.
- Belum push/PR atau review A2. Remote tetap tidak memiliki refs pada 27 November 2026.
- Katalog 24 issue tersedia lokal; issue GitHub, collaborator dan proteksi belum dibuat/diverifikasi.

## Pembaruan 27 November 2026

Ditambahkan `--verify-manifest`: hitung ulang QA dan tolak perubahan sumber,
kontrak, retained IDs, exclusions, atau metadata manifest. Mode ini tidak menulis
file. Tidak ada perubahan pada raw dataset maupun draft manifest yang sudah ada.

Pengujian dalam container Python 3.12 sementara, dataset read-only:

| Command | Hasil | Exit |
|---|---|---:|
| `ruff format ml/data.py ml/tests/test_data.py` (Ruff 0.11.13) | Dua file diformat | 0 |
| `ruff check ml/data.py ml/tests/test_data.py` | Semua check lulus | 0 |
| `python -m unittest discover -s ml/tests -p test_data.py -v` | 10 test lulus | 0 |
| `python -m ml.data --verify-manifest` | Manifest cocok, train retained 2478 | 0 |

Test tambahan: manifest diedit/sumber berubah, jumlah split tidak sesuai,
JSON rusak, dan UTF-8 invalid. Keluaran `qa_failed` untuk fixture satu record
adalah negative test yang sengaja menguji exit 1; bukan hasil dataset asli.
Ruff dipasang hanya di container sementara, tidak mengubah dependency proyek A3.

## Integrasi F2 dan ekspor — 28 November 2026

Branch `feature/M1.1-final-manifest` berasal dari `sprint-0` commit `b1e51ed`.
Validator memakai `Aspect`/`Polarity` F2, menghasilkan tujuh target integer dengan
teks asli dan ID sumber. Output lokal: train 2478, validation 100, test 400.
Manifest `data/manifests/v1.json` format 1.0, status `exported_pending_review`;
`training_ready=false` hingga review A2 dan merge, bukan penilaian kualitas model.

| Pemeriksaan dalam Python 3.12 container (raw mount read-only) | Hasil |
|---|---|
| Ruff 0.11.13 format dua file QA dan `ruff check ml` | Exit 0 |
| `python -m unittest discover -s ml/tests -p "test_*.py" -v` | 17 test lulus, exit 0 (13 QA + 4 F2) |
| `python -m ml.data --out-dir data/processed/v1 --manifest data/manifests/v1.json` | Exit 0 |
| Perintah sama ditambah `--verify-manifest` | Exit 0; seluruh output cocok |
| `Get-FileHash` pada ketiga raw dibanding draft sebelum ekspor dan v1 | Semua cocok; raw tidak berubah |

Test baru membuktikan label kosong menjadi tujuh tidak-disebut, mapping negatif
sesuai F2, dedup hanya train, gold tetap utuh, ekspor deterministik, output rusak
ditolak, output berbeda tidak ditimpa, dan directory raw tidak boleh menjadi output.
Hash output lengkap berada pada manifest. Raw/processed diabaikan Git dan tidak
disertakan dalam PR. Tidak ada training, inferensi, atau evaluasi test model.

Sumber/lisensi tercatat pada `docs/dataset-provenance.md`. Bukti ini tidak
menggantikan review A2, izin distribusi tambahan, atau pengujian runtime Docker A5.
