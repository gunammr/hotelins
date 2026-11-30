# M3.3 — Perbandingan pada validation

M1.3 dan M2.3 dievaluasi pada 100 ulasan validation, tujuh aspek dan empat polaritas. Mean macro-F1 baseline 0,541716 dan IndoBERT 0,603769 (selisih +0,062053).

| Aspek | Baseline | IndoBERT | Selisih |
|---|---:|---:|---:|
| LOKASI | 0.3378 | 0.4105 | +0.0727 |
| KEBERSIHAN | 0.5782 | 0.5715 | -0.0067 |
| PELAYANAN | 0.6080 | 0.6506 | +0.0425 |
| KAMAR_FASILITAS | 0.5838 | 0.6543 | +0.0705 |
| HARGA | 0.5440 | 0.7012 | +0.1572 |
| MAKANAN_MINUMAN | 0.5790 | 0.6522 | +0.0733 |
| FASILITAS_PENDUKUNG | 0.5612 | 0.5861 | +0.0248 |

Seed 42. LR 2e-5 mencapai 0,601660 pada epoch 4; LR 3e-5 mencapai 0,603769 pada epoch 5 dan dipilih. Kedua kandidat menjalani lima epoch. Run pada commit 32224f4 menggunakan RTX 4060 Laptop, PyTorch 2.7.1+cu126, microbatch 2, batch efektif 16 dan berlangsung 1.349 detik. Ringkasan ditulis trainer setelah reload offline dan verifikasi metrik. Sumber: reports/experiments/baseline-validation.json dan artefak lokal m23-run1/{epochs.jsonl,summary.json}.

Selisih melampaui ambang validation 0,02 pada satu seed. Keputusan deployment menunggu benchmark A5 pada CPU target (p95 per ulasan maksimal 2 detik, RSS worker maksimal 2 GB). Evaluasi test dijadwalkan setelah seleksi dan freeze.
