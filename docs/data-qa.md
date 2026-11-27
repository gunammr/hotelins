# Menjalankan QA dataset (M1.1)

Pemilik: Guna (A1). Reviewer: Agung (A2). Memakai Python 3.12 standard library.

```powershell
python -m unittest discover -s ml/tests -p test_data.py -v
python -m ml.data --help
python -m ml.data --raw-dir Datasets --manifest data/manifests/v1.draft.json
python -m ml.data --verify-manifest
```

Jika Python lokal belum tersedia, gunakan image Python 3.12 sebagai alat sementara; ini bukan konfigurasi Docker aplikasi milik A5:

```powershell
docker run --rm --mount "type=bind,source=${PWD},target=/work" --mount "type=bind,source=${PWD}/Datasets,target=/work/Datasets,readonly" -w /work python:3.12-slim python -m ml.data
```

Validator memeriksa tipe record, ID unik per split, teks/metadata kosong, rating, verified, serta aspek/polaritas dan aspek duplikat. Normalisasi leakage mengikuti RULES: NFKC, casefold, dan whitespace. Train yang overlap gold dikeluarkan dari rencana, lalu duplikat internal memilih ID terkecil. Gold tidak diubah. Manifest hanya menyimpan hash, hitungan, ID dan alasan pengecualian; tidak menyimpan teks ulasan.

Exit 0 berarti pemeriksaan QA yang tersedia lulus, **bukan** persetujuan training. Exit 1 berarti schema/sumber bermasalah atau temuan blocking. Count baseline 2480/100/400 diverifikasi, tetapi jumlah train bersih dihitung dari data, tidak dipaksakan menjadi 2478.

`--verify-manifest` membaca manifest tanpa menulis ulang, menjalankan QA kembali,
dan membandingkan seluruh hasil. Perubahan hash sumber/kontrak, exclusions,
retained IDs, status, atau field manifest yang hilang menghasilkan exit 1.
Jika tidak cocok, tinjau penyebabnya sebelum membuat ulang draft; jangan sekadar
mengubah hash agar pemeriksaan lulus. Pemeriksaan ini mendeteksi perubahan,
bukan tanda tangan digital atau pengganti review A2.

## Batas implementasi sebelum F2

Nama label sementara dibaca dari tabel kanonik RULES.md. Tidak ada enum ML kedua. Setelah F2 merged, A1 bersama reviewer A2 mengganti pembaca kontrak dengan enum/interface F2 yang sebenarnya, menambahkan contract test, dan menuntaskan CLI `--out-dir`, output bersih beserta checksum, serta perluasan label melalui kontrak A2. Jangan menambahkan ketujuh kelas output dari logika terpisah.

Manifest `v1.draft.json` memiliki `training_ready: false`. Belum ada `v1.json` final atau processed data. Near-duplicate, izin distribusi, integrasi F2, dan review A2 tetap terbuka. Pemeriksaan integritas gold tidak menjalankan model atau mengevaluasi test.
