# M4.1 — Peak RSS worker IndoBERT

## Ringkasan

- Model: `indobert-m23`, dijalankan pada CPU.
- Peak `VmHWM` proses worker sejak startup: **1.429.401.600 bytes (1.363,184 MiB)**. Nilai ini di bawah target memori 2 GB.
- Workload: **95/95 job berstatus DONE** dan **95/95 hasil valid**, masing-masing memiliki tujuh aspek.
- Worker dijalankan sebagai proses Django `python manage.py run_absa_worker`.

## Metrik P95

| Metrik | Nilai | Definisi dan sumber |
|---|---:|---|
| P95 inferensi IndoBERT CPU standalone | **403,204495 ms** (sekitar **403,20 ms**) | Benchmark serial CPU mandiri atas 95 review; bukan pengukuran inferensi dalam proses Django worker. |
| P95 antrean sampai hasil tersimpan | **5,77579 detik** (sekitar **5,776 detik**) | Waktu dari `Review.created_at` sampai `AnalysisResult.processed_at` pada workload worker. Mencakup waktu antre dan penyimpanan, bukan inferensi murni. |

Kedua angka P95 mengukur hal yang berbeda dan berasal dari laporan yang berbeda. Jangan menafsirkan P95 antrean worker sebagai latency inferensi.

## Interpretasi VmHWM

`VmHWM` sudah mencapai nilai puncak sebelum workload 95 job dimulai dan tidak meningkat selama workload. Angka peak di atas adalah high-water mark proses sejak startup, termasuk pemuatan model; angka tersebut bukan penggunaan memori incremental akibat 95 job.

## Bukti

- Laporan worker RSS: [worker_rss_indobert_20261130T162736Z.json](./worker_rss_indobert_20261130T162736Z.json)
- Status dan validasi hasil 95 job: [worker_rss_indobert_20261130T162736Z_jobs.csv](./worker_rss_indobert_20261130T162736Z_jobs.csv)
- Sampel `VmRSS`/`VmHWM`: [worker_rss_indobert_20261130T162736Z_rss.csv](./worker_rss_indobert_20261130T162736Z_rss.csv)
- Sumber P95 inferensi CPU standalone: [benchmark_models_20261130T103800_330896Z.json](./benchmark_models_20261130T103800_330896Z.json) dan [benchmark_models_20261130T103800_330896Z.csv](./benchmark_models_20261130T103800_330896Z.csv)
