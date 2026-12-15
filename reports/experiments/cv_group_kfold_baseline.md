# Group K-Fold CV — baseline

Eksperimen tambahan pasca-freeze; gold validation + test dipakai hanya untuk evaluasi fold, bukan tuning atau pemilihan ulang model. Hotel yang sama tidak melintasi train dan evaluasi fold.

**Batas interpretasi:** konfigurasi model sebelumnya dipilih memakai validation gold. Karena CV ini mengevaluasi ulang validation gold bersama test gold, hasilnya adalah pemeriksaan tambahan pasca-pemilihan, bukan estimasi independen untuk memilih model.

Manifest SHA-256: `9b5de8ef1d2f92d0d34f0b789743b3b8ee6732b6ec1ea29bb386f67ab6d21de2`. K=5, seed=42, strata sumber label (silver/gold) + rating. Simpangan baku memakai rumus sampel (n−1).

| Fold | Train silver | Eval gold | Hotel train | Hotel eval | Mean macro-F1 |
|---:|---:|---:|---:|---:|---:|
| 1 | 1984 | 101 | 1393 | 97 | 0.5492 |
| 2 | 1982 | 99 | 1390 | 93 | 0.5330 |
| 3 | 1982 | 100 | 1390 | 96 | 0.5412 |
| 4 | 1982 | 100 | 1390 | 93 | 0.5696 |
| 5 | 1982 | 100 | 1389 | 94 | 0.5731 |

Rata-rata lima fold: **0.5532 ± 0.0175**.

| Aspek | Mean macro-F1 | Std sampel |
|---|---:|---:|
| LOKASI | 0.4434 | 0.0863 |
| KEBERSIHAN | 0.5496 | 0.0381 |
| PELAYANAN | 0.5867 | 0.0259 |
| KAMAR_FASILITAS | 0.6461 | 0.0813 |
| HARGA | 0.5714 | 0.0477 |
| MAKANAN_MINUMAN | 0.5788 | 0.0134 |
| FASILITAS_PENDUKUNG | 0.4967 | 0.0524 |
