# M4.1 — Peak RSS worker baseline-v1

## Ringkasan

- Run: `20261130T182601Z-5a7a6bf8`; database test `hotelins_test`.
- Model: `baseline-v1` (`tfidf-logistic-regression`), CPU; worker Django terpisah, PID 1, `python manage.py run_absa_worker`.
- Workload: **95/95 review**, **95/95 job DONE**, **95/95 hasil valid**, tujuh aspek per hasil.
- Peak worker `VmHWM`: **171491328 bytes** (163.547 MiB); batas 2 GiB = 2147483648 bytes; target **terpenuhi**.
- Peak sampled `VmRSS`: **171491328 bytes** (163.547 MiB).

## Waktu

- Submission serial: **3.591374 s**.
- Total dari awal submission sampai hasil terakhir tersimpan: **4.311273 s**.
- `Review.created_at` sampai `AnalysisResult.processed_at` (antrean + inference + penyimpanan): n=95, mean=1.114351, median=1.144666, P95=1.990108, max=2.005791 detik.
- P95 nearest-rank memakai rank **91** dari 95; waktu antrean-hingga-hasil bukan inferensi murni.

## Metodologi dan validasi

- Sampling target 0,25 detik dari `/proc/1/status` worker; nilai kB dikonversi ke bytes. VmHWM mencakup startup dan pemuatan model.
- 95 submission serial memakai HTTP nyata `POST /api/v1/reviews/`, CSRF dan Idempotency-Key UUID unik. Worker terpisah memproses job secara normal; predictor tidak dipanggil langsung.
- Transport berbeda dari bukti IndoBERT yang memakai Django test client. Teks workload disintesis terkontrol; teks asli IndoBERT tidak tersedia sehingga isi teks tidak diklaim identik.
- Review smoke test `90793730-de7d-4a1e-8283-1eb999c2be6d` tetap dipertahankan dan tidak dihitung dalam 95. Cleanup benchmark belum dilakukan; data benchmark tetap berada di database test.
- Teks review mentah dan prediksi lengkap tidak disimpan dalam bukti.

## Bukti

- JSON: `worker_rss_baseline_20261130T182601Z-5a7a6bf8.json`
- Status/validitas per job: `worker_rss_baseline_20261130T182601Z-5a7a6bf8_jobs.csv`
- Sampel VmRSS/VmHWM: `worker_rss_baseline_20261130T182601Z-5a7a6bf8_rss.csv`
