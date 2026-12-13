# Group K-Fold CV — indobert

Eksperimen tambahan pasca-freeze; gold validation + test dipakai hanya untuk evaluasi fold, bukan tuning atau pemilihan ulang model. Hotel yang sama tidak melintasi train dan evaluasi fold.

**Batas interpretasi:** konfigurasi model sebelumnya dipilih memakai validation gold. Karena CV ini mengevaluasi ulang validation gold bersama test gold, hasilnya adalah pemeriksaan tambahan pasca-pemilihan, bukan estimasi independen untuk memilih model.

Manifest SHA-256: `9b5de8ef1d2f92d0d34f0b789743b3b8ee6732b6ec1ea29bb386f67ab6d21de2`. K=5, seed=42, strata sumber label (silver/gold) + rating. Simpangan baku memakai rumus sampel (n−1).

| Fold | Train silver | Eval gold | Hotel train | Hotel eval | Mean macro-F1 |
|---:|---:|---:|---:|---:|---:|
| 1 | 1984 | 101 | 1393 | 97 | 0.5776 |
| 2 | 1982 | 99 | 1390 | 93 | 0.5911 |
| 3 | 1982 | 100 | 1390 | 96 | 0.5617 |
| 4 | 1982 | 100 | 1390 | 93 | 0.6071 |
| 5 | 1982 | 100 | 1389 | 94 | 0.5910 |

Rata-rata lima fold: **0.5857 ± 0.0170**.

| Aspek | Mean macro-F1 | Std sampel |
|---|---:|---:|
| LOKASI | 0.4459 | 0.0531 |
| KEBERSIHAN | 0.5306 | 0.0457 |
| PELAYANAN | 0.6258 | 0.0188 |
| KAMAR_FASILITAS | 0.6462 | 0.0187 |
| HARGA | 0.6519 | 0.0883 |
| MAKANAN_MINUMAN | 0.6282 | 0.0275 |
| FASILITAS_PENDUKUNG | 0.5714 | 0.0265 |

Fold 1 dan 2 memakai hasil CPU dari handoff tim (PyTorch 2.7.1+cpu). Fold 3 sampai 5 dilatih dari epoch pertama pada NVIDIA GeForce RTX 4060 Laptop GPU (PyTorch 2.7.1+cu126). Durasi total lima fold tidak tercatat.
