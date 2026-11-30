# Katalog issue Sprint 0–4

Pemilik koordinasi: A1. Reviewer: A4. Draft lokal; belum diterbitkan ke GitHub.

Setiap baris katalog menjadi satu issue induk; subtugas menjadi checklist atau issue tertaut. Salin spesifikasi file/output/DoD dari PLANNING bagian 7; dokumen itu tetap sumber utama. Isi assignee setelah username anggota tersedia. Label: sprint-0 sampai sprint-4, task ID, dan jenis pekerjaan. Jangan tandai selesai sebelum bukti tersedia.

## 24 issue induk

| ID | Tugas | Pemilik induk (subtugas lain) | Reviewer utama | Sprint | Kesulitan | Effort | Dependensi |
|---|---|---|---|---|---|---|---|
| F1 | Fondasi repository dan Django | A3 | A5 | S0 | S | 1,5 | AC0.1 (repo kosong) |
| F2 | Kontrak ML executable | A2 | A5 | S0 | S | 1,0 | - |
| F3 | Komponen UI bersama | A4 | A3 | S0 | S | 1,5 | - |
| D1 | Lingkungan Docker | A5 | A3 | S0, S2 | T | 2,0 | D1.1: F1; D1.2: B2.1, I1.2, M1.4 |
| M1 | Dataset bersih dan baseline | A2 (M1.1, M1.2: A1) | A1 (M1.1, M1.2: A2; M1.4: A5) | S0–S2 | T | 4,0 | F2, lock F1 |
| M2 | Eksperimen IndoBERT | A2 | A1 | S0–S2 | T + GPU | 2,25 | F2, M1.1 |
| M3 | Evaluator dan perbandingan validation | A2 (M3.2: A1) | A1 (M3.2: A2) | S1–S2 | S | 1,75 | F2; M3.3: M1.3, M2.3 |
| M4 | Bundle, benchmark resource, seleksi | A2 (M4.1: A5) | A5 (M4.1: A2) | S3 | S | 1,0 | M1.4, M2.3, M3.3, D1.2 |
| M5 | Evaluasi test final | A2 | A1 | S3 | S | 1,5 | M4.2 |
| B1 | Akun, penyimpanan ulasan, schema hasil | A3 | A5 (B1.2: A4) | S1–S2 | T | 3,0 | F1, F2, B2.1; B1.2: I1.2 |
| B2 | Model dan pengelolaan hotel | A3 (B2.2: A4) | A4 (B2.2: A3) | S1–S2 | R | 1,5 | B2.1: F1; B2.2: B2.1, F3, B1.1 |
| B3 | Impor, ekspor, pencarian | A3 | A4 | S2 | T | 2,5 | B1.1, B2.1, F2 |
| U1 | Halaman publik | A4 | A3 | S1 | S | 2,0 | F3, B1.1, B2.1 |
| U2 | Layar admin pendukung | A4 | A5 | S2 | S | 1,5 | F3, B1.2, B3, I1.2 |
| U3 | UI analitik admin | A4 | A5 | S1–S2 | S | 1,5 | F3; U3.2: I2.2 |
| I1 | Eksekusi worker | A5 | A3 (I1.1, I1.3: A2) | S0–S2 | T | 3,25 | F1, F2; I1.2: B1.1; I1.3: M1.4 |
| I2 | Agregasi dashboard | A5 | A3 (I2.2: A4) | S1–S2 | S | 2,0 | F2, B1.1, fixture Q1.1; I2.2: I1.2 |
| I3 | Integrasi alur penuh | A1 (I3.1: A3; I3.2: A5) | A4 (I3.1: A1; I3.2: A3) | S2 | T | 2,0 | B1–B3, U1–U3, I1, I2, M1.4, D1.2 |
| Q1 | Matriks kebutuhan dan regresi | A1 (Q1.4: A3) | A4 (Q1.4: A1) | S1–S3 | S | 3,0 | Q1.2: I3; Q1.3: Q1.2 dan perbaikan |
| Q2 | UAT dan usability | A1 (Q2.2: A4) | A4 (Q2.2: A1) | S3 | S | 2,5 | I3 |
| D2 | NFR dan deployment | A5 (D2.2: A3; D2.4: A1) | A3 (D2.2: A5; D2.3: A2) | S3–S4 | T | 2,5 | D1, I3; rilis final: M4.2 |
| AC0 | Referensi, template, kalender, repository | A1 | A4 | S0–S1 | R | 0,75 + 0,5/anggota | - |
| AC1 | Artikel dan bukti kontribusi | A1 (penulis semua anggota) | Semua anggota | S0–S4 | S | 0,75 koord + 1,5/anggota | AC0, M5, Q1, Q2, D2 |
| R1 | Rilis dan paket pengumpulan | A1 (R1.1: A3) | A5 (R1.1: A2; R1.2: A4) | S4 | R | 1,0 | Q1, Q2, D2, AC1 |

## Checklist subtugas untuk issue

- [ ] **AC0.1** A1 Guna, rev A4, 0,5 HO (koordinasi). Repository GitHub privat, undangan lima anggota, proteksi `main` (wajib PR, satu approval, CI wajib setelah F1), label sprint/ID, 24 issue induk + subtugas dengan owner/reviewer/DoD, `.github/pull_request_template.md`, `docs/contributions.md`, `docs/submission-checklist.md` berisi kalender kuliah, tenggat, dan status template IEEE. Terima bila semua anggota bisa clone dan membuka PR. Bukti: belum ada.

- [ ] **F1** A3 Udhena, rev A5, 1,5 HO. PR bootstrap (`.gitignore`, `.gitattributes`, tiga dokumen) lalu skeleton Django lima app, lock requirements, CI PostgreSQL, `/health/live/` dan `/health/ready/`, README awal. Bukti: belum ada.

- [ ] **F2** A2 Agung, rev A5, 1,0 HO. `ml/schema.py`, interface `ml/inference.py`, contract tests. Bukti: belum ada.

- [ ] **M2.1** A2 Agung, rev A1, 0,25 HO. `reports/experiments/compute-plan.md`: akses GPU terverifikasi (jenis, VRAM, kuota, lokasi), versi CUDA/Torch, rencana penyimpanan checkpoint. Bila GPU tidak tersedia, catat sebagai blocker pada hari 2. Bukti: belum ada.

- [ ] **M1.1** A1 Guna, rev A2, 1,0 HO. `ml/data.py` (CLI `--help`, exit code bukan nol saat gagal), `ml/tests/test_data.py`, `data/manifests/v1.json`: validasi schema, jumlah 2.480/100/400, label, missing value, duplikat ID/teks, overlap train dengan gold, exclusions beralasan, hash sumber/output. Raw tidak berubah. Memakai enum F2 setelah merge. Bukti: belum ada.

- [ ] **F3** A4 Gek, rev A3, 1,5 HO. `templates/base.html`, `static/css/tokens.css`, `static/vendor/` + manifest, `docs/ui-map.md` (14 halaman dan semua state). Bukti: belum ada.

- [ ] **D1.1** A5 Chokro, rev A3, 1,0 HO. `Dockerfile` (target runtime/development), `compose.yaml` (db, init migrate, web), `compose.dev.yaml`, `.dockerignore`, `.env.example`. Terima bila clean build, init exit 0, `/health/ready/` 200, dan volume DB bertahan setelah down/up. Bukti: belum ada.

- [ ] **I1.1** A5 Chokro, rev A2, 0,5 HO. Skeleton `run_absa_worker` dan `check_worker`; bundle dimuat sekali melalui interface F2; tanpa bundle worker hidup, backoff, not-ready `model_missing`, tidak ada fallback prediksi. Service worker ditambahkan ke Compose. Bukti: belum ada.

- [ ] **M1.2** A1 Guna, rev A2, 0,5 HO. `reports/data-quality.md`: statistik per split, distribusi label per aspek × empat kelas termasuk support netral/zero, missing value, duplikat, kandidat near-duplicate untuk review manual, catatan lisensi/atribusi. Bukti: belum ada.

- [ ] **Q1.1** A1 Guna, rev A4, 1,25 HO. `docs/rtm-matrix.md` dan `reports/testing/test-plan.md`: FR-01–13 dan NFR-01–08 ke route/modul, test case T-01–19 positif/negatif, skenario UAT-01–10, nilai hitung manual untuk fixture analitik I2.1. Terima bila setiap FR/NFR memiliki test case dan pemilik modul menyetujui. Bukti: belum ada.

- [ ] **M3.2** A1 Guna, rev A2, 0,5 HO. `ml/tests/test_metrics.py` dengan nilai hitung manual independen: empat label eksplisit, label kosong, zero support. Bukti: belum ada.

- [ ] **AC0.2** Pemilik A1 Guna, reviewer A4; koordinasi 0,25 HO, kontribusi setiap anggota 0,5 HO. `docs/literature-matrix.md`: minimal 10 artikel kredibel dengan DOI/link, metode, dataset, hasil, gap; setiap anggota membaca dan memverifikasi minimal dua artikel. Bukti: belum ada.

- [ ] **M1.3** A2 Agung, rev A1, 2,0 HO. `ml/preprocessing.py` (jalur utama + ablation stopword/stemming), `ml/train_baseline.py`, `ml/configs/baseline.json`, grid pada validation, log. Terima bila vectorizer fit train saja, run ulang seed 42 reproducible, convergence warning ditangani, tidak ada evaluasi test. Bukti: belum ada.

- [ ] **M3.1** A2 Agung, rev A1, 0,75 HO. `ml/evaluate.py` split validation: tujuh macro-F1 empat kelas, mean, support, confusion matrix; lulus `test_metrics.py`. Bukti: belum ada.

- [ ] **M2.2** A2 Agung, rev A1, 0,75 HO. `ml/train_indobert.py`, `ml/configs/indobert.json`, `requirements/train.in`, smoke run subset train, revision hash dipin, truncation rate per split. Bukti: belum ada.

- [ ] **B1.1** A3 Udhena, rev A5, 2,5 HO. Login/logout; Review, SubmissionReceipt; schema AnalysisJob/AnalysisResult/AspectSentiment + migrations; `enqueue_review`; service create/update/delete dengan version; `POST/GET /api/v1/reviews/`. Urutan PR: schema Review, schema analysis + enqueue, service write, API. Bukti: belum ada.

- [ ] **B2.1** A3 Udhena, rev A4, 0,5 HO. Model hotel/fasilitas/jenis kamar/galeri + migrations, allowlist asset key, `seed_hotel` idempotent. Bukti: belum ada.

- [ ] **U1** A4 Gek, rev A3, 2,0 HO. Beranda, Tentang, Jenis Kamar, Ulasan, Berikan Ulasan; submit via fetch dengan Idempotency-Key; membaca DB setelah B1.1/B2.1 merged (fixture berlabel sebelum itu). Bukti: belum ada.

- [ ] **U3.1** A4 Gek, rev A5, 0,5 HO. Template dashboard analitik dan `static/js/charts.js` memakai fixture JSON berlabel DEMO sesuai field RULES bagian 6. Bukti: belum ada.

- [ ] **I1.2** A5 Chokro, rev A3, 2,0 HO. `apps/analysis/jobs.py`: claim, lease, complete, fail, retry, penolakan hasil stale; worker loop; test `TransactionTestCase` dengan fake predictor khusus test. Progres 2026-11-30 (kode dari `feature/absa-worker`, sudah ada di `sprint-1`): `claim_next_job`, `complete_job`, `fail_job`, `retry_failed_job`, worker loop, dan `check_worker` tersedia. `tests.integration.test_worker_flow` memakai `TransactionTestCase` dengan `FixturePredictor` khusus test: 9 test (tujuh aspek unik, lease expiry, attempt final menjadi failed, jadwal retry kontrak, prediksi tidak valid tanpa retry, penolakan hasil stale setelah edit, requeue, concurrent claim melewati job terkunci, atomisitas completion) lulus di PostgreSQL 17 lewat `docker compose ... exec web python manage.py test tests.integration.test_worker_flow`, exit 0. Worker tanpa bundle melaporkan `model_missing` (`check_worker` exit 1) dan tidak meng-claim job. Belum selesai: review A3 dan merge ke `main`; belum dicentang.

- [ ] **I2.1** A5 Chokro, rev A3, 1,0 HO. `apps/analytics/services.py` sesuai rumus RULES bagian 7; lulus fixture hitung manual dari Q1.1. Progres 2026-11-30 (kode dari `feature/absa-worker`, sudah ada di `sprint-1`): `get_analytics_data()` membaca satu snapshot SELECT dan memakai hasil terkini dari model aktif; rating dihitung sekali per ulasan atas seluruh N, persentase sentimen memakai jumlah penyebutan, pending/processing/failed/stale dihitung terpisah dan tidak masuk C. `apps.analytics.tests` (5 test, termasuk oracle hitung manual Q1.1, penyebut nol menghasilkan `null`, hasil tidak lengkap dihitung stale) lulus di PostgreSQL 17, exit 0. Belum mencakup filter dasar/analisis dan tren (di luar I2.1). Belum selesai: review A3 dan merge ke `main`; belum dicentang.

- [ ] **M1.4** A2 Agung, rev A5, 0,5 HO, hari pertama Sprint 2 (memblokir I1.3). Bundle `baseline-v1` dengan manifest dan checksum, loader baseline di `ml/inference.py`, bundle hilang/rusak gagal jelas, prosedur distribusi melalui release privat atau folder bersama. Bukti: belum ada.

- [ ] **M2.3** A2 Agung, rev A1, 1,25 HO. Grid IndoBERT (learning rate 2e-5/3e-5, early stopping), checkpoint terpilih via validation, bundle dapat dimuat offline. Bukti: belum ada.

- [ ] **M3.3** A2 Agung, rev A1, 0,5 HO. `reports/experiments/validation-comparison.md` untuk kedua model; test belum dibuka. Bukti: belum ada.

- [ ] **B1.2** A3 Udhena, rev A4, 0,5 HO. Admin API list/detail/PATCH (version, 409)/DELETE/retry (memanggil fungsi retry milik A5), field analisis dan status pada API publik/admin. Bukti: belum ada.

- [ ] **B3** A3 Udhena, rev A4, 2,5 HO. Impor CSV/JSON/JSONL preview/commit, ImportBatch, ekspor CSV/JSON, filter bersama `apps/reviews/filters.py`. Bukti: belum ada.

- [ ] **I3.1** A3 Udhena, rev A1, 0,5 HO. `tests/integration/test_review_flow.py`: submit, edit, hapus, impor, status job, konsistensi agregasi. Bukti: belum ada.

- [ ] **U2** A4 Gek, rev A5, 1,5 HO. Login template, daftar/detail ulasan admin dengan status dan retry, layar impor upload/preview/progres/unduh. Bukti: belum ada.

- [ ] **U3.2** A4 Gek, rev A5, 1,0 HO. Dashboard, Analisis Sentimen, Analisis Aspek, Indikasi Keluhan terhubung endpoint nyata dengan filter; fixture nonaktif di mode final. Bukti: belum ada.

- [ ] **B2.2** A4 Gek, rev A3, 1,0 HO. Form, view, dan template dashboard hotel (profil, fasilitas, kamar, galeri asset key); perubahan tampil di halaman publik. Bukti: belum ada.

- [ ] **I1.3** A5 Chokro, rev A2, 0,75 HO. Worker memakai bundle nyata, `check_worker` lengkap, `reanalyze_reviews`. Bukti: belum ada.

- [ ] **I2.2** A5 Chokro, rev A4, 1,0 HO. Endpoint summary, aspects, trends, by-rating, filter bersama. Bukti: belum ada.

- [ ] **D1.2** A5 Chokro, rev A3, 1,0 HO. Init menjalankan `seed_hotel`, model mount read-only, quickstart README Docker, uji dua laptop; A2 memverifikasi bundle termuat di container. Bukti: belum ada.

- [ ] **I3.2** A5 Chokro, rev A3, 0,5 HO. `tests/integration/test_worker_flow.py` dan skrip smoke dengan bundle nyata di Docker. Bukti: belum ada.

- [ ] **I3.3** A1 Guna, rev A4, 1,0 HO. `reports/testing/integration.md`: eksekusi skenario end-to-end pada stack Docker, 14 halaman terhubung, bug dicatat sebagai issue dan diuji ulang. Bukti: belum ada.

- [ ] **Q1.2** A1 Guna, rev A4, 0,5 HO. Eksekusi test case FR pada build integrasi; status lulus/gagal/belum diuji dicatat apa adanya. Bukti: belum ada.

- [ ] **M4.1** A5 Chokro, rev A2, 0,5 HO, hari 11. `reports/experiments/resource-benchmark.md`: p95 inference satu ulasan dan RSS worker untuk kedua bundle pada CPU, hardware dinyatakan. Bukti: belum ada.

- [ ] **M4.2** A2 Agung, rev A5, 0,5 HO. `reports/experiments/model-selection.md` mengikuti kriteria bagian 3, tag freeze dengan hash config/bundle. Test hanya dibuka setelah PR ini merged. Bukti: belum ada.

- [ ] **M5** A2 Agung, rev A1, 1,5 HO. Evaluasi test kedua model, tujuh confusion matrix per model, error analysis, laporan eksperimen. Bukti: belum ada.

- [ ] **D2.1** A5 Chokro, rev A3, 1,0 HO. Deployment HTTPS, settings produksi, probe uptime mulai hari 11 dengan kandidat baseline; jika model terpilih berubah, rilis terkontrol + `reanalyze_reviews --all`. Bukti: belum ada.

- [ ] **D2.2** A3 Udhena, rev A5, 0,5 HO. Prosedur backup `pg_dump` dan restore pada database uji, terdokumentasi dan diuji. Bukti: belum ada.

- [ ] **D2.3** A5 Chokro, rev A2, 0,75 HO. Benchmark NFR-03 1.000 ulasan per tahap dan end-to-end, p95 submit/dashboard. Bukti: belum ada.

- [ ] **D2.4** A1 Guna, rev A3, 0,25 HO. `reports/testing/nonfunctional.md`: NFR-01–08 dengan bukti dari D2.1–D2.3, hasil gagal ditulis gagal. Bukti: belum ada.

- [ ] **Q1.3** A1 Guna, rev A4, 0,5 HO. Black-box final, retest semua perbaikan, daftar regresi. Bukti: belum ada.

- [ ] **Q1.4** A3 Udhena, rev A1, 0,75 HO. Regresi backend: auth, CSRF, XSS, akses admin, constraint DB, impor edge case. Bukti: belum ada.

- [ ] **Q2.1** A1 Guna, rev A4, 1,0 HO. `reports/testing/uat.md`: UAT-01–10 dengan persetujuan responden dan keterbatasan. Bukti: belum ada.

- [ ] **Q2.2** A4 Gek, rev A1, 1,5 HO. Uji responsif 360/1366 px, keyboard, usability, perbaikan UI dan bukti screenshot. Bukti: belum ada.

- [ ] **AC1.1** Pemilik A1, reviewer A3; kontribusi semua anggota, berjalan sejak Sprint 0. `docs/contributions.md` per PR: tanggal, ID, output, pengujian, reviewer; literatur dan eksperimen tercatat saat dikerjakan. Bukti: belum ada.

- [ ] **AC1.2** Pemilik A1, reviewer A4; penulis semua anggota sesuai tabel, sekitar 1,5 HO per anggota. Bagian artikel sesuai tabel di bawah, ditulis sendiri oleh anggota. Bukti: belum ada.

- [ ] **AC1.3** A1 Guna, review semua, 0,5 HO (koordinasi). Peer-review internal, evaluasi diri tim (IK2b), format template IEEE A4, PUEBI, verifikasi referensi, pemeriksaan similarity/AI melalui jalur resmi. Bukti: belum ada.

- [ ] **R1.1** A3 Udhena, rev A2, 0,5 HO. README final dan uji jalan dari clean checkout termasuk pengambilan bundle. Bukti: belum ada.

- [ ] **R1.2** A1 Guna, rev A4, 0,5 HO (koordinasi). ZIP `NIM_Kelompok_Judul Tugas`, checklist pengumpulan, artikel DOCX/PDF, bukti kontribusi. Bukti: belum ada.

- [ ] **R1.3** Pemilik A1, reviewer A5; peserta semua anggota. Rehearsal demo; setiap anggota menjelaskan modul dan kontribusinya; regresi pada perbaikan terakhir. Probe uptime 7 hari (A5) selesai dan dilaporkan. Bukti: belum ada.
