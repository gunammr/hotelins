# M4.1 — Resource benchmark

## Ringkasan

Benchmark membandingkan inference standalone CPU dan resource proses Django worker untuk dua bundle. P95 standalone dan P95 worker adalah metrik berbeda. Kriteria resource pada [PLANNING.md](../../PLANNING.md) adalah P95 inference satu ulasan maksimal 2 detik dan RSS worker maksimal 2 GB.

| Model | P95 inference standalone | Peak RSS standalone (VmHWM) | Peak worker VmHWM | Peak sampled worker VmRSS | Job worker valid | Pencapaian target |
|---|---:|---:|---:|---:|---:|---|
| IndoBERT (`indobert-selected` standalone; `indobert-m23` worker) | 403,204495 ms | 1.404.776.448 bytes (1.339,699 MiB) | 1.429.401.600 bytes (1.363,184 MiB) | 947.052.544 bytes (903,180 MiB) | 95/95; 7 aspek; schema 1.0 | P95 ≤2 s: lulus. VmHWM <2 GiB: lulus. |
| Baseline (`baseline-v1`) | 1.687,074214 ms | 139.272.192 bytes (132,820 MiB) | 171.491.328 bytes (163,547 MiB) | 171.491.328 bytes (163,547 MiB) | 95/95; 7 aspek; schema 1.0 | P95 ≤2 s: lulus. VmHWM <2 GiB: lulus. |

Batas pembanding worker yang digunakan adalah 2 GiB = 2.147.483.648 bytes; kedua VmHWM juga berada di bawah 2.000.000.000 bytes. Peak RSS standalone disajikan terpisah dari RSS worker dan bukan pengganti metrik worker pada kriteria deployment.

## Inference standalone

Laporan standalone menjalankan 95 review per model pada CPU, dengan lima warm-up per model, satu CPU thread, dan P95 nearest-rank pada rank ke-91. Peak RSS-nya adalah VmHWM proses benchmark yang mencakup load model dan warm-up.

| Bundle | P95 | Mean | Maksimum |
|---|---:|---:|---:|
| `indobert-selected` | 403,204495 ms | 145,965853 ms | 537,099294 ms |
| `baseline-v1` | 1.687,074214 ms | 645,277265 ms | 8.212,504002 ms |

P95 kedua model memenuhi ambang 2 detik. Maksimum baseline 8.212,504002 ms jauh di atas P95 dan tetap perlu dicatat; hasil ini tidak mengubah perbandingan P95 dan tidak boleh disembunyikan. Standalone memakai CPU satu thread. Nama model IndoBERT pada laporan standalone adalah `indobert-selected`, sedangkan konfigurasi worker melaporkan `indobert-m23`; bukti standalone menunjuk ke bundle selected IndoBERT yang sama path-nya dengan laporan worker.

## Django worker: queue-to-result

Angka berikut mengukur selang `Review.created_at` sampai `AnalysisResult.processed_at`. Metrik ini mencakup antrean, inference, dan penyimpanan, sehingga **bukan** inference latency murni dan bukan angka yang dipakai untuk menggantikan P95 standalone.

| Model worker | Mean | Median | P95 nearest-rank (rank 91) | Maksimum |
|---|---:|---:|---:|---:|
| `indobert-m23` | 3,961818 s | 3,941114 s | 5,775790 s | 5,954342 s |
| `baseline-v1` | 1,114351 s | 1,144666 s | 1,990108 s | 2,005791 s |

Nilai queue-to-result ini tidak menentukan lulus/gagalnya kriteria inference P95. Kondisi proses worker juga berbeda: laporan IndoBERT mencatat enam CPU thread pada WSL2, sedangkan bukti worker baseline tidak mencatat jumlah thread. Karena itu angka queue-to-result bukan perbandingan terkontrol atas latency model.

## Metode dan batas interpretasi

- Kedua workload worker memproses 95 job secara serial dengan concurrency worker 1. Setiap job valid memiliki `model_version` yang sesuai, `schema_version=1.0`, dan tepat tujuh aspek kanonik.
- IndoBERT mengirim submission melalui Django test client; baseline mengirim 95 request serial melalui HTTP nyata ke `POST /api/v1/reviews/`. Keduanya menggunakan jalur aplikasi untuk membuat job, lalu worker Django terpisah memprosesnya. Perbedaan transport ini dicatat; waktu submission bukan metrik inference.
- Teks review mentah tidak disimpan dalam bukti IndoBERT. Teks baseline juga tidak disimpan dan menggunakan input sintetis terkontrol. **Teks workload kedua run tidak diklaim identik**, sehingga perbedaan latency worker tidak boleh ditafsirkan sebagai efek model saja.
- Sampling worker mengambil `VmRSS` dan `VmHWM` dari `/proc/1/status` dengan target interval 0,25 detik. `VmHWM` adalah high-water mark proses sejak startup, termasuk load model. IndoBERT sudah mencapai HWM sebelum workload dan tidak meningkat; HWM baseline naik 1.904.640 bytes dari sampel awal selama workload.
- Peak worker VmRSS adalah peak dari sampel berkala, sedangkan VmHWM adalah high-water mark kernel. Keduanya tidak dapat dipertukarkan.
- Cleanup IndoBERT tercatat selesai. Cleanup baseline belum dilakukan pada saat laporan ini dibuat; 95 review benchmark dan satu review smoke test masih tersimpan pada database test. Review smoke tidak termasuk workload baseline.
- Hasil M4.1 ini memenuhi ambang resource P95 dan VmHWM untuk kedua model. Laporan ini **tidak** membekukan model atau menggantikan keputusan seleksi M4.2 yang juga memerlukan hasil macro-F1 validation.

## Bukti sumber

### Standalone

- [JSON benchmark model](../testing/benchmarks/benchmark_models_20261130T103800_330896Z.json)
- [CSV latency per review](../testing/benchmarks/benchmark_models_20261130T103800_330896Z.csv)

### Worker IndoBERT

- [Ringkasan worker RSS](../testing/benchmarks/worker_rss_indobert_20261130T162736Z.md)
- [JSON worker RSS](../testing/benchmarks/worker_rss_indobert_20261130T162736Z.json)
- [CSV job dan validasi](../testing/benchmarks/worker_rss_indobert_20261130T162736Z_jobs.csv)
- [CSV sampel RSS](../testing/benchmarks/worker_rss_indobert_20261130T162736Z_rss.csv)

### Worker baseline-v1

- [Ringkasan worker RSS](../testing/benchmarks/worker_rss_baseline_20261130T182601Z-5a7a6bf8.md)
- [JSON worker RSS](../testing/benchmarks/worker_rss_baseline_20261130T182601Z-5a7a6bf8.json)
- [CSV job dan validasi](../testing/benchmarks/worker_rss_baseline_20261130T182601Z-5a7a6bf8_jobs.csv)
- [CSV sampel RSS](../testing/benchmarks/worker_rss_baseline_20261130T182601Z-5a7a6bf8_rss.csv)
