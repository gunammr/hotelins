# Perencanaan implementasi HOTELINS

Tanggal keputusan: 25 November 2026 (Asia/Makassar). Baseline awal mencatat keputusan teknis, restrukturisasi sprint, dan pembagian kerja final. Status implementasi aktual dan bukti terbaru dicatat pada checklist sprint; dokumen ini melanjutkan audit yang telah diterima, bukan hasil eksperimen baru.

**Status: G0, G1, dan G2 tertutup (2026-12-01); Sprint 3 berjalan.**

**Perubahan scope 11 Desember 2026 (arahan dosen disampaikan pengguna):** presentasi dan penyelesaian proyek memprioritaskan inti sains data. UAT responden Q2.1 dikeluarkan dari scope aktif dan bukan syarat Gate G3. Skenario UAT-01–10 tetap disimpan sebagai jejak rencana awal, berstatus belum dilakukan; tidak ada hasil atau persetujuan responden yang diklaim. Catatan historis sebelum keputusan ini dibaca menurut tanggalnya. Pengujian fungsional dan bukti evaluasi model yang sudah direncanakan tetap dicatat sesuai hasil nyata.

## 1. Tujuan, sumber, dan batas pekerjaan

HOTELINS adalah aplikasi satu hotel untuk informasi properti, pengumpulan/manajemen ulasan berbahasa Indonesia, dan analitik tujuh aspek. Produk akhir mencakup aplikasi web Python yang berfungsi, perbandingan TF-IDF + Logistic Regression dengan IndoBERT, evaluasi perangkat lunak, deployment, bukti kontribusi lima anggota, dan artikel IEEE A4 DOCX/PDF yang ditulis anggota.

Sumber proyek yang dipertahankan:

- `Tugas Kelompok 1/2408561012_Kelompok 3_HOTEL MANAGEMENT AND GUEST REVIEW ANALYTICS SYSTEM.docx` dan PDF-nya.
- `Tugas Kelompok 1/RTM PS Informatika - PjBL_ProyekAwal tugas 1.pdf`.
- `Tugas Kelompok 2/RTM PS Informatika - PjBL_ProyekFinal (1).pdf`.
- `Tugas Kelompok 1/Diagram/`, `Tugas Kelompok 1/UI/`, dan `Datasets/`.

Scope tidak mencakup booking, pembayaran, operasi inventori kamar, multi-hotel/multi-cabang, prediksi harga/okupansi, atau model generatif. Jenis kamar merupakan informasi publik. Semua FR-01 sampai FR-13 tetap masuk deliverable. Penyederhanaan implementasi tidak membatalkan kebutuhan RTM.

`RULES.md` merupakan sumber tunggal kontrak data, API, aturan analitik, kepemilikan file, dan standar kolaborasi. `AGENTS.md` mengatur cara agent bekerja. Dokumen ini mengatur keputusan arsitektur, sprint, tugas, dependensi, dan bukti penyelesaiannya.

## 2. Asumsi kerja

1. Pembagian peran pada bagian 5 adalah keputusan final tim (25 November 2026) dan menggantikan penugasan awal berdasarkan urutan sampul. Kode A1–A5 tetap mengikuti urutan anggota. Penukaran pemilik dilakukan melalui PR dokumentasi tanpa mengubah output/dependensi.
2. Seluruh laptop dapat menjalankan Docker Compose v2 dan Linux containers; asumsi minimum RAM host 8 GB dengan sekitar 4 GB tersedia untuk stack baseline. Ukur pemakaian aktual pada D1.
3. Server final berupa satu host Linux atau platform container yang menyediakan HTTPS dan proses worker yang tetap hidup. Anggaran, domain, dan penyedia belum dipilih; tidak ada pembelian layanan dalam rencana ini.
4. Training IndoBERT dapat memakai satu GPU bersama/notebook eksternal. Akses GPU belum terverifikasi; diperiksa pada M2.1 (Sprint 0) sebelum menjanjikan durasi.
5. Tenggat kalender belum tersedia. Sprint memakai hari kerja relatif: Sprint 0 dua hari, Sprint 1–3 masing-masing empat hari, Sprint 4 tiga hari, ditambah dua hari buffer (total sekitar 19 hari kerja). RTM menyebut pelaksanaan minggu ke-14–15 dan evaluasi individu pertemuan ke-16. Jika kalender yang tersisa lebih pendek, AC0.1 mencatatnya sebagai blocker dan tim memutuskan penjadwalan ulang secara tertulis; jangan memotong FR/NFR diam-diam.
6. Template IEEE yang disediakan dosen belum ditemukan. Pemerolehan template dan format peer-review dicatat sebagai pekerjaan AC0.1, bukan diasumsikan selesai.
7. Angka statistik dan konten hotel pada mockup adalah ilustrasi. Data demo harus diberi penanda dan dipisahkan dari data hotel sebenarnya.
8. Effort ditulis dalam hari-orang (HO); 1 HO setara sekitar 5–6 jam kerja fokus. Angka ini estimasi relatif untuk menyeimbangkan beban, bukan komitmen waktu training atau tenggat.

## 3. Keputusan teknis final untuk implementasi

| Area | Keputusan | Alasan |
|---|---|---|
| Backend | Python 3.12, Django 5.2 LTS, Django ORM, forms, session authentication | Autentikasi, validasi, migrasi, dan pengujian tersedia dalam satu framework; lebih sedikit integrasi untuk tim kecil |
| Frontend | Django Templates, Bootstrap 5.3, CSS proyek, vanilla JavaScript, Chart.js 4 | Memenuhi mockup tanpa SPA, server Node, atau pipeline frontend terpisah; aset vendor disimpan lokal dan dipin |
| Database | PostgreSQL 17 pada development, CI, dan deployment | Transaksi dan row locking mendukung worker; menghindari perbedaan SQLite vs PostgreSQL saat integrasi |
| Struktur | Satu monolit modular Django dan paket Python `ml/` | Tidak perlu microservice, gateway, atau API ML melalui jaringan |
| ABSA | Worker mengimpor adapter `ml.inference`; model dimuat sekali saat worker mulai | Web tidak menjalankan inference dalam request; kontrak model bisa dipakai kedua pendekatan |
| Asinkron | Tabel job PostgreSQL + satu management-command worker | Menggunakan database yang sudah dibutuhkan; tidak menambah Redis/Celery. Protokol retry dan lease wajib diuji |
| Model awal | TF-IDF bersama + tujuh Logistic Regression multiclass | Target deployment CPU sederhana, sekaligus baseline penelitian; belum ada klaim skor |
| IndoBERT | `indobenchmark/indobert-base-p1`, satu encoder bersama dan tujuh head softmax 4 kelas | Tujuh output aspek tidak memerlukan tujuh encoder penuh; revisi istilah classifier independen pada rancangan |
| Server aplikasi | Gunicorn di container Linux; WhiteNoise untuk static | Deployment sederhana; HTTPS melalui ingress/proxy platform host |
| Docker | `db`, `web`, `worker`; `init` sekali jalan | Satu image aplikasi dipakai web/worker/init; training bukan layanan aplikasi |
| Testing | Django test runner, `unittest`, PostgreSQL, Ruff; checklist browser/UAT | Satu jalur pengujian dasar; tidak menambah framework test sebelum ada kebutuhan |

Keluarga versi di atas sudah dipilih; patch Python/dependensi, digest image, dan versi vendor yang persis harus dikunci dan dibuktikan kompatibel pada F1. Jangan menganggap lockfile sudah tersedia.

### Penyelarasan hasil audit

- Login menggunakan username melalui Django User bawaan; email opsional. Akun admin dibuat operator, bukan registrasi publik. Link daftar di mockup diganti petunjuk hubungi administrator; pemulihan password memakai operator/CLI. Catat penyelarasan ini dalam matriks kebutuhan, tanpa membuka registrasi admin.
- Nama tamu opsional, default tampilan `Tamu anonim`. Tidak ada akun Guest atau `guest_id` untuk tamu publik.
- Ulasan minimal 10 dan maksimal 5.000 karakter setelah trim. Batas 500 pada mockup direvisi agar cocok dengan data; panjang token model ditangani terpisah, tanpa memotong teks yang disimpan.
- Form publik dan impor memakai service validasi/penyimpanan yang sama. JSONL ditambahkan sebagai format impor eksplisit selain CSV dan JSON array; tidak menyamakan JSONL dengan JSON biasa.
- Simpan tujuh prediksi per hasil, termasuk `TIDAK_DISEBUT`. Tidak melatih atau menyimpan `overall_sentiment`; UI memakai jumlah aspek positif/negatif/netral. Ini menggantikan field ambigu pada ERD.
- Keluhan: sekurangnya satu aspek negatif pada hasil terkini. Statistik memakai definisi penyebut pada RULES, tidak menghitung sentimen aspek seolah-olah jumlah ulasan.
- Tren berdasarkan tanggal sumber `reviewed_at` yang diketahui. Tanggal impor `created_at` terpisah; tanggal tidak diketahui tidak direkayasa. Tidak ada tren historis dari dataset benchmark tanpa timestamp.
- Konten galeri/kamar memakai aset static yang sumber penggunaannya dicatat. Admin memilih asset key yang sudah tersedia; upload foto umum tidak ditambahkan ke scope. Form edit tetap mendukung seluruh data properti/kamar/fasilitas.
- Model dan dataset benchmark tidak otomatis mengisi database ulasan hotel. Dataset multi-hotel hanya untuk riset; impor operasional memerlukan kecocokan hotel.
- Ekspor CSV/JSON hasil analisis disertakan untuk memenuhi tombol Unduh Hasil pada mockup; hanya admin dan mengikuti filter yang sama.
- Tambahkan tampilan loading, kosong, pending, gagal, retry, validasi, dan responsif pada implementasi 14 halaman.

### Target kinerja dan keputusan model

Baseline adalah model deployment awal setelah berhasil dilatih dan dievaluasi. Model terlatih belum tersedia; mock predictor hanya boleh dipakai pada test/UI development dan diberi label jelas, tidak untuk demo final.

Sebelum membuka hasil test, pilih kandidat deployment dengan rata-rata macro-F1 empat kelas pada tujuh aspek di validation. IndoBERT menggantikan baseline hanya bila peningkatan absolut minimal 0,02 dan lolos batas resource CPU target: p95 inference satu ulasan maksimal 2 detik dan RSS worker maksimal 2 GB. Ini adalah kriteria seleksi proyek, bukan hasil pengukuran. Bekukan model terpilih, lalu laporkan evaluasi test untuk kedua model; jangan mengganti pilihan berdasarkan test. Jika baseline sendiri gagal memenuhi kebutuhan, tugas tetap belum selesai.

NFR-03 asli tetap dicatat: analisis dan visualisasi 1.000 ulasan maksimal 3 detik. Ukur terpisah waktu penerimaan impor, antrean, inference, penyimpanan, dan render, serta total end-to-end dari submit sampai hasil lengkap terlihat. Asinkron tidak membuktikan target 3 detik terpenuhi. Benchmark pada hardware yang dinyatakan, warm/cold model, dan panjang ulasan yang dilaporkan. Jika gagal, lampirkan bukti dan ajukan perubahan NFR kepada dosen; tidak boleh menandai lulus atau mengganti target diam-diam.

Target tambahan engineering: p95 submit ulasan maksimal 1 detik dan p95 dashboard maksimal 2 detik untuk 1.000 ulasan pada host pengujian, tanpa menunggu inference. NFR uptime 99% diukur setiap 60 detik selama 7 hari menjelang demo; hitung seluruh kegagalan probe, laporkan periode sebenarnya jika lebih pendek. Target tambahan tidak menggantikan RTM/NFR asli.

## 4. Struktur repository target

Hanya tiga Markdown utama sudah dibuat pada tahap perencanaan. Path lain di bawah merupakan target implementasi; folder sumber awal tetap dipertahankan. Pemilik setiap path ditetapkan pada RULES bagian 3.

```text
hotelins/
  PLANNING.md                     # keputusan, sprint, status
  AGENTS.md                       # instruksi coding agent
  RULES.md                        # standar, kontrak, kepemilikan file
  README.md                       # quickstart setelah F1/D1
  manage.py
  config/                         # settings/base.py, dev.py, prod.py, build.py; urls.py/wsgi.py
  apps/
    accounts/                     # login/logout, akses admin; Django User bawaan
    hotels/                       # profil, fasilitas, jenis kamar, galeri
    reviews/                      # CRUD, impor/ekspor, service write, idempotensi
    analysis/                     # schema job/hasil, enqueue, worker, status/retry
    analytics/                    # query agregasi read-only dan JSON charts
  ml/
    schema.py                     # enum dan kontrak bebas Django
    data.py                       # validasi/deduplikasi/manifest dataset
    preprocessing.py              # preprocessing model dan target tujuh aspek
    train_baseline.py
    train_indobert.py
    evaluate.py
    inference.py                  # load_predictor, predict
    configs/                      # konfigurasi eksperimen
    tests/                        # unit dan contract tests
  templates/
    base.html
    public/                       # halaman tamu
    dashboard/                    # dashboard admin khusus HOTELINS
    accounts/
  static/
    vendor/                       # Bootstrap/Chart.js dan manifest hash/lisensi
    css/                          # tokens.css, public.css, dashboard.css
    js/
    images/                       # aset hotel dengan provenance
  tests/integration/              # lintas aplikasi dan worker
  Datasets/                       # sumber audit, tidak diubah
  data/processed/                 # data turunan, diabaikan Git
  data/manifests/                 # checksum dan daftar pengecualian, masuk Git
  artifacts/models/<version>/    # model lokal, diabaikan Git
  reports/data-quality.md         # laporan kualitas dataset
  reports/experiments/            # configs, metrics, ringkasan; raw predictions tidak di Git
  reports/testing/               # bukti FR/NFR/UAT/integrasi
  docs/                          # matriks RTM, keputusan perubahan, panduan operator, kontribusi
  requirements/                  # base.in/.txt, dev.in/.txt, train.in/.txt
  docker/                         # entrypoint dan konfigurasi container
  Dockerfile
  compose.yaml                    # dasar, dapat dipakai demo lokal
  compose.dev.yaml                # bind mount source dan runserver
  .dockerignore
  .env.example
  .github/workflows/ci.yml
  Tugas Kelompok 1/               # sumber laporan, RTM, diagram, UI
  Tugas Kelompok 2/               # RTM final dan keluaran akademik
```

`apps/*/tests/` dan `apps/*/migrations/` berada bersama app terkait. Direktori baru memakai lowercase; nama sumber lama tidak diubah massal. Setiap app memisahkan route halaman (`urls.py`, `views.py`) dari route JSON (`api_urls.py`, `api.py`) agar frontend dan backend tidak mengedit file yang sama.

## 5. Tim, peran, dan kepemilikan

### Peran final

| Kode | Anggota | Role | Pemilik utama | Bukan tanggung jawab utama |
|---|---|---|---|---|
| A1 | I Komang Guna Januarta (2408561012) | Data QA, software testing, dokumentasi, koordinasi proyek | Validasi dataset dan manifest, laporan kualitas data, test plan dan matriks RTM, fixture hitung manual, integration/black-box testing, UAT, bug tracking, laporan NFR, koordinasi sprint, literatur, artikel, paket pengumpulan | Training LR, fine-tuning IndoBERT, tuning, classifier, core ML, setup Docker, memperbaiki bug modul lain |
| A2 | I Gusti Ngurah Agung Putra Hartayasa (2408561079) | Machine learning engineer | Kontrak ML, preprocessing model, TF-IDF + tujuh LR, IndoBERT, tuning, evaluator, perbandingan validation, seleksi/freeze, evaluasi test, confusion matrix, error analysis, ekspor bundle | Schema DB, worker, Docker, UI |
| A3 | I Made Udhena Yurisaram (2408561092) | Backend engineer | Fondasi Django/CI, PostgreSQL dan migrations, auth, model hotel, CRUD/service ulasan, schema penyimpanan hasil prediksi dan `enqueue_review`, API JSON ulasan, impor/ekspor, test keamanan backend, backup/restore | Protokol worker, formula analitik, template/CSS |
| A4 | I Gusti Ayu Agung Gek Suandewi (2408561126) | Frontend engineer | Base layout, 14 halaman, view halaman dan form UI hotel, login template, admin UI, dashboard Chart.js, responsivitas, usability | Validasi bisnis di server, perubahan label/polaritas di browser |
| A5 | Komang Chokro Kresna Raindra (2408561143) | ML integration, analytics, DevOps | Worker dan protokol antrean, status/retry, integrasi bundle ke worker, agregasi analitik dan endpoint, Docker/Compose, benchmark resource, deployment, healthcheck, NFR operasional | Training model, schema review, UI dashboard |

Detail kepemilikan per path dan aturan perubahan lintas modul ada di RULES bagian 3. Satu tugas dan satu subtugas hanya memiliki satu pemilik; pemilik subtugas bertanggung jawab atas output dan tes bagiannya sendiri. Pemilik tugas induk mengurus integrasi/gate, bukan mengejar pekerjaan harian anggota lain. Koordinasikan hanya dependency atau blocker yang benar-benar menghambat.

### Alur bug dan perbaikan

Bug dicatat singkat di grup atau GitHub Issue (langkah reproduksi, hasil diharapkan/aktual). Pemilik modul biasanya memperbaiki; siapa pun boleh memperbaiki bila lebih cepat, asal mengabari pemilik. Penemu bug (terutama A1 saat testing) menguji ulang setelah diperbaiki.

### Workflow GitHub ringkas

`main` hanya berisi kode yang lulus CI. Setiap sprint punya branch integrasi `sprint-N`. Anggota membuat branch pendek `feature/<ID>-<topik>` (atau `fix/`, `docs/`), lalu merge ke `sprint-N` setelah tes sendiri lulus; review boleh tetapi tidak wajib. Di akhir sprint, satu PR `sprint-N` → `main` dengan CI hijau (dan satu approval bila proteksi GitHub meminta; siapa pun boleh memberikannya). Aturan lengkap pada RULES bagian 9.

## 6. Sprint, status, dan gate

**Cara kerja (disederhanakan 2026-11-30):** setiap anggota mengerjakan dan menguji modulnya sendiri. Satu tugas dianggap **selesai** bila (1) fiturnya berjalan, (2) tes sendiri lulus dan hasil dicatat singkat, dan (3) kodenya ada di branch integrasi `sprint-N` dengan CI hijau bila tersedia. Review rutin tidak wajib; minta pemeriksaan silang untuk perubahan berisiko atau bila pemilik membutuhkan bantuan. Tugas sprint berikutnya boleh dimulai lebih awal bila dependensinya siap dan tidak menghambat gate aktif; status gate tetap mengikuti kriteria dan bukti di bagian ini. Gate ditutup setelah semua kriteria dan bukti terpenuhi di branch integrasi. Setelah itu koordinator mengurus satu PR `sprint-N` → `main`; approval mengikuti proteksi branch yang aktif. Detail proses ada di RULES bagian 9–10. Aturan integritas tetap berlaku: jangan mengarang hasil, angka, atau status, dan tulis apa adanya bila belum selesai.

Legenda: `[x]` selesai, `[~]` berjalan/sebagian (lihat catatan), `[ ]` belum. `PLANNING.md` adalah satu-satunya papan status aktif; `docs/task-board.md` adalah draf lokal lama dan tidak perlu dipelihara. Rincian spesifikasi per tugas ada di bagian 7. Riwayat bukti panjang Sprint 0–1 ada di [`docs/archive/planning-status-2026-11-30.md`](docs/archive/planning-status-2026-11-30.md).

**Jadwal dan blocker (30 November 2026):** presentasi/demo proyek jatuh tempo **1 Desember 2026 pagi** (jam dan format belum diketahui). Roadmap ±19 hari kerja tidak muat sebelum presentasi; tim memutuskan sendiri apa yang ditunjukkan dan apa yang disajikan sebagai rencana. Format peer-review resmi baru dikirim dosen setelah demo akhir. Pengumpul: ketua A2, NIM 2408561079, berkas `NIM_Kelompok_Judul Tugas`. Repository tetap public (keputusan tim); dataset mentah/olahan, secret, dan model tidak boleh masuk Git.

### Sprint 0: Project Foundation — **gate G0 tertutup 2026-11-30**

- [x] **AC0.1** A1. Repo, `main` terproteksi, akses lima anggota, 24 issue, catatan kalender/template. Repo public sesuai keputusan tim; username A4 `suandewi24126-tech`.
- [x] **F1** A3. Fondasi lima app Django, lock requirements, CI PostgreSQL, health endpoints.
- [x] **F2** A2. `ml/schema.py`, `ml/inference.py`, contract test.
- [x] **M2.1** A2. Akses GPU dan rencana checkpoint (`reports/experiments/compute-plan.md`).
- [x] **M1.1** A1. Validasi dataset 2.478/100/400, manifest v1 (`training_ready=false`).
- [x] **F3** A4. `base.html`, tokens, vendor manifest, `docs/ui-map.md`; keyboard dan 360/1366 px diuji.
- [x] **D1.1** A5. Dockerfile/Compose, digest dipin; stack naik di dua laptop (laporan tim).
- [x] **I1.1** A5. Worker dan `check_worker` (`model_missing` bila tanpa bundle).

**Gate G0 (tertutup):** stack dev naik di dua laptop; CI hijau; contract test `ml.schema` lulus; manifest v1 terverifikasi; `base.html` terbaca di 360/1366 px; repo, issue, dan kontribusi tercatat.

### Sprint 1: Core Implementation — **gate G1 tertutup 2026-11-30**

- [x] **B1.1** A3. Login/logout staf, Review, SubmissionReceipt, schema analysis, `enqueue_review`, service tulis versioned, `POST/GET /api/v1/reviews/`. 30 test integrasi. Impor ada di B3.
- [x] **B2.1** A3. Model hotel/fasilitas/kamar/galeri, `seed_hotel` idempotent. Allowlist aset kosong sampai ada aset terverifikasi.
- [x] **I1.2** A5. `claim/complete/fail/retry`, lease, penolakan hasil stale, worker loop. 9 test `TransactionTestCase`.
- [x] **I2.1** A5. `get_analytics_data()` sesuai RULES bagian 7. 5 test, termasuk oracle hitung manual.
- [x] **U1** A4. Lima halaman publik membaca DB, submit via fetch dengan Idempotency-Key. Katalog kamar memakai fallback sampai B2.2.
- [x] **U3.1** A4. Dashboard KPI dan dua chart (data DEMO berlabel) lewat `static/js/charts.js`.
- [x] **M1.3** A2. Baseline TF-IDF+LR, grid 24 konfigurasi pada validation (mean macro-F1 0,5417), seed 42 reproducible. Tanpa evaluasi test.
- [x] **M3.1** A2. `ml/evaluate.py` pada split validation.
- [x] **M2.2** A2. Smoke run IndoBERT (16 teks, 1 step, CPU).
- [x] **M3.2** A1. `ml/tests/test_metrics.py` dengan oracle manual independen.
- [x] **M1.2** A1. `reports/data-quality.md`. Catatan: near-duplicate semantik belum ditinjau manual (opsional).
- [x] **Q1.1** A1. `docs/rtm-matrix.md` dan `reports/testing/test-plan.md`. Catatan: kolom status di kedua dokumen masih menyebut "belum diuji"; A1 menyegarkan sambil menjalankan Q1.2.
- [~] **AC0.2** A1 (semua anggota baca dua artikel). `docs/literature-matrix.md` berisi 10 kandidat; A4 sudah memverifikasi dua artikel. Anggota lain membaca artikelnya sendiri; tidak menghalangi sprint berikutnya.

**Gate G1 (tertutup):** (1) submit publik menyimpan Review + job pending secara atomik, replay idempotent, auth/CSRF/validasi lulus di PostgreSQL; (2) worker lulus tes concurrent claim, lease, retry, stale; (3) analitik lulus fixture hitung manual; (4) grid baseline, evaluator, dan smoke IndoBERT selesai; (5) lima halaman publik membaca DB, test plan dan matriks RTM ada. Bukti 2026-11-30: `manage.py test apps tests` 78 OK, ML 24 OK, Ruff lulus, smoke submit end-to-end (POST 201, replay 200, rating tidak valid 400, tanpa CSRF 403), manifest terverifikasi. Langkah berikut: PR `sprint-1` → `main`.

### Sprint 2: Integration & Feature Completion — **gate G2 tertutup 2026-12-01**

Tujuan: semua komponen terhubung. Alur: tamu mengirim ulasan → tersimpan → worker memproses dengan model nyata → tujuh aspek tersimpan → dashboard menampilkan hasil. Urutan prioritas: **M1.4 dulu** (bundle model), karena I1.3 dan seluruh alur nyata bergantung padanya.

| ID | Pemilik | Output | Status |
|---|---|---|---|
| M1.4 | A2 | Bundle `baseline-v1` + manifest/checksum, loader di `ml/inference.py`, gagal jelas bila bundle hilang/rusak. Bukti: [handoff baseline-v1](reports/experiments/baseline-v1-handoff.md), tes loader dan 700/700 prediksi validation cocok | [x] |
| M2.3 | A2 | Grid IndoBERT, checkpoint terpilih via validation, bundle dapat dimuat offline | [x] — hasil validation dan prosedur offline tercatat. |
| M3.3 | A2 | `reports/experiments/validation-comparison.md` kedua model (test belum dibuka) | [x] |
| I1.3 | A5 | Worker memakai bundle nyata, `check_worker` lengkap, `reanalyze_reviews` | [x] — image `inference` (`torch==2.7.1+cpu`) + bundle `indobert-m23` terpasang read-only; `check_worker` exit 0 (`Worker ready.`). |
| I2.2 | A5 | Endpoint summary, aspects, trends, by-rating, filter bersama | [x] — endpoint dan tes kontrak/filter ada di suite gabungan. |
| D1.2 | A5 | Init menjalankan `seed_hotel`, model mount read-only, quickstart README Docker | [x] — init idempotent, quickstart dan mount read-only terverifikasi. |
| I3.2 | A5 | `tests/integration/test_worker_flow.py` + smoke dengan bundle nyata di Docker | [x] — smoke nyata dan tes flow lulus pada run tercatat; bundle tidak tersedia untuk pengulangan saat ini. |
| B1.2 | A3 | Admin API list/detail/PATCH (version, 409)/DELETE/retry; field analisis dan status | [x] — suite PostgreSQL termasuk konflik versi dan retry lulus. |
| B3 | A3 | Impor CSV/JSON/JSONL preview/commit, ImportBatch, ekspor, filter bersama | [x] — parser dan flow impor/ekspor/filter lulus pada suite PostgreSQL. |
| I3.1 | A3 | Test integrasi submit, edit, hapus, impor, status job, konsistensi agregasi | [x] — 41 tes `test_review_flow` dan suite gabungan lulus. |
| U2 | A4 | Login template, daftar/detail ulasan admin + retry, layar impor | [x] — browser smoke mencakup login, submit, list/filter/detail, retry/edit/hapus, dan preview impor; bukan UAT. |
| U3.2 | A4 | Dashboard dan tiga halaman analisis terhubung endpoint nyata dengan filter | [x] — empat halaman dan filter rating diuji di browser; endpoint nyata merespons 200. |
| B2.2 | A4 | Form/view/template dashboard hotel; perubahan tampil di halaman publik | [x] — profil/fasilitas/kamar, CRUD galeri allowlist (`tests/test_b2_2_hotel_dashboard.py`), dan aset hotel + `static/images/hotel/PROVENANCE.md` terintegrasi via PR #55. |
| I3.3 | A1 | `reports/testing/integration.md`: skenario end-to-end di Docker, bug dicatat | [x] — `check_worker` ready, `test_real_model_flow` lulus offline, dan browser end-to-end memverifikasi 7 aspek + `model_version=indobert-m23` di UI admin. |
| Q1.2 | A1 | Eksekusi test case FR; lulus/gagal/belum diuji dicatat apa adanya | [~] — 106 tes Django (105 lulus, satu opt-in skip), 29 ML, 41 review-flow, dan browser smoke UI lulus; beberapa FR, UAT, serta benchmark tetap belum dikerjakan. |

**Catatan A3 sebelum PR #52 diintegrasikan (2026-11-30):** Implementasi B1.2/B3/I3.1 telah tersedia, tetapi saat itu tes DB timeout sehingga status masih parsial; hasil verifikasi setelah integrasi dicatat di pembaruan status terbaru di bawah.

**Catatan A5 sebelum PR #52 diintegrasikan (2026-11-30):** Pada snapshot awal, `reanalyze_reviews`, init/seed, quickstart Docker dan integrasi branch belum tersedia. Catatan kinerja historis: satu job sintetis selesai di worker; PID 1 mencatat `VmHWM=1,431,273,472` bytes (1,364.97 MiB). Status setelah integrasi ada pada pembaruan terbaru di bawah.

**Snapshot sebelum PR #52 diintegrasikan (2026-11-30):** Pada `feature/S2-integration-takeover`, PR #43, head PR #50 dan commit Q1.2 digabung lokal; reanalysis, init/seed, quickstart, halaman admin/analitik nyata, serta form hotel dan CRUD galeri allowlist ditambahkan. Pada snapshot itu branch belum masuk `sprint-2` dan bundle belum tersedia; status setelah merge diperbarui di bawah.

**Snapshot bundle lokal sebelum smoke runtime 2026-11-30:** Pengguna menyediakan ZIP IndoBERT selected, diekstrak ke `artifacts/models/indobert-m23/` (diabaikan Git). Struktur tujuh head dan hash hasil ekstraksi diverifikasi; rincian di `reports/testing/integration.md`. Smoke nyata kemudian berhasil dan dicatat di bawah; pada checkout sekarang mount model kembali kosong, sehingga worker tidak siap untuk pengulangan.

**Bukti smoke runtime nyata sebelumnya (2026-11-30):** Image worker CPU dibangun ulang dari lock dan bundle IndoBERT dimuat tanpa jaringan. Dua prediksi contoh memenuhi tujuh aspek; tes opt-in `tests.integration.test_real_model_flow` pada database uji PostgreSQL lulus untuk submit, worker, edit, hasil terkini, dan API publik. Worker dev `check_worker` ready, web dan worker memakai `indobert-m23`, mount `/models` baca saja, readiness HTTP 200; init dua kali membuat satu hotel demo lalu tidak mengubahnya. Smoke ini historis dan belum dapat diulang dari checkout sekarang. Rincian dan batas pada `reports/testing/integration.md`; review pemilik, walkthrough browser, dan gate G2 masih terbuka.

**Pemeriksaan Sprint 2 setelah merge PR #52 (2026-11-30, branch `sprint-2`, basis commit `887b198` + perubahan lokal):** `docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py test apps tests` menemukan 106 tes (105 lulus, 1 smoke opt-in dilewati); suite ML 29 lulus; `tests.integration.test_review_flow` 41 lulus. Ruff check/format dan `git diff --check` lulus. Tes menegaskan agregat retry, `model_version` pada detail admin, teks sumber tidak dipreprocess saat disimpan, dan test vector baseline/ablation. Reproducer T-08 sempat menemukan spasi ganda/akhir setelah URL diganti token `url`; `ml.preprocessing.baseline_text` diperbaiki dan test regresinya lulus. `/health/ready/` HTTP 200, tetapi `check_worker` saat ini gagal `model_missing` karena mount read-only `/models` menunjuk ke folder bundle yang kosong. Smoke model nyata tidak dapat diulang sekarang; walkthrough browser untuk U2/U3.2/dashboard serta aset galeri terverifikasi masih terbuka; G2 belum ditutup. Perubahan belum dipush/PR.

**Gate G2:** (1) alur end-to-end jalan di Docker dengan bundle nyata, bukan mock; (2) edit, retry, hapus memperbarui agregasi dan versi model terlihat admin; (3) halaman terhubung tanpa fixture aktif; (4) perbandingan validation kedua model selesai, atau blocker IndoBERT dicatat dengan keputusan tim; (5) bug yang menghalangi tercatat dan ada yang memperbaiki.

**Pembaruan browser internal 2026-11-30:** `scripts/g2_ui_walkthrough.py` berhasil pada stack dev: dashboard dan tiga halaman analitik beserta filter rating; login, submit sintetis, daftar/filter/detail/retry/edit/hapus admin; preview impor satu baris tanpa commit. Semua API yang diuji merespons sesuai kontrak; akun/review/batch sementara dibersihkan. Bukti ringkas: `reports/testing/g2-ui-walkthrough.json`. Ini browser smoke internal, bukan UAT dan bukan benchmark. **G2 masih terbuka:** `check_worker` gagal `model_missing`; `artifacts/models` kosong, sehingga smoke worker dengan bundle nyata belum dapat diulang. Perlu bundle tepercaya yang cocok `MODEL_VERSION=baseline-v1`, dipasang read-only, lalu ulangi `check_worker` dan smoke Docker serta pastikan versi hasil nyata terlihat pada detail admin. Perbandingan validation M3.3 selesai. UAT Q2.1 dan benchmark NFR-03 M4.1/D2.3 adalah pekerjaan Sprint 3, bukan kriteria eksplisit G2; jangan mengklaimnya sebelum dikerjakan.

**Keputusan mulai Sprint 3 paralel (2026-11-30):** anggota tidak perlu menunggu G2 untuk mulai tugas Sprint 3 yang dependensinya siap. Sprint 2 tetap menjadi gate yang belum selesai; jangan mengubah status G2, menyatakan pekerjaan tertunda sebagai lulus, atau mempromosikan `sprint-2` ke `main` sebelum bukti G2 lengkap. Gunakan branch fitur sesuai RULES, cantumkan ID tugas Sprint 3, dan uji hasil sendiri. Bagian Sprint 3 tetap `[ ]` sampai output dan tes tiap task benar-benar tersedia.

#### Mulai dari mana per anggota

Catatan: arahan di bawah adalah snapshot kickoff 2026-11-30. G2 dinyatakan tertutup pada 2026-12-01; checklist Sprint 3 di bawah bagian ini menunjukkan status task terbaru.

- **A1 Guna — Q1.3, Q2.1, D2.4:** mulai black-box Q1.3 pada fitur yang sudah dapat dijalankan; catat hasil per kasus pada matriks/FR execution dan tandai yang belum diuji. Siapkan skenario, persetujuan, serta jadwal UAT Q2.1 sekarang, tetapi lakukan sesi dan catat hasil hanya bersama responden yang benar-benar setuju. Buat daftar bukti NFR D2.4 dan isi setelah data pengukuran A5 tersedia. Browser smoke internal bukan UAT.
- **A2 Agung — M4.2, M5, bantuan G2:** siapkan lembar keputusan M4.2 dari hasil validation yang sudah ada dan berikan bundle `baseline-v1` tepercaya beserta manifest/checksum kepada A5 melalui kanal artefak tim yang disetujui. Jangan menetapkan model final sebelum hasil M4.1 tersedia; jangan membuka/evaluasi split test untuk M5 sebelum freeze model dan config tercatat. Jangan menaruh bundle di Git.
- **A3 Udhena — Q1.4, D2.2:** mulai regresi backend untuk auth, CSRF, akses admin, constraint, dan edge case impor menggunakan PostgreSQL/test database. Kerjakan backup lalu restore hanya pada database uji yang disposable; dokumentasikan command dan bukti, jangan menjalankan restore ke DB development berisi data tanpa persetujuan/backup. Task ini tidak menunggu bundle model. README quickstart dipelihara sebagai dokumentasi operasional A3.
- **A4 Gek — Q2.2, bantuan G2:** mulai uji keyboard dan layout pada lebar 360 px serta 1366 px, catat temuan dan bukti screenshot. Uji usability dapat berjalan tanpa bundle; setelah A5 berhasil memuat model nyata, bantu verifikasi bahwa hasil dan `model_version` tampil pada detail admin. Tandai masalah sesuai pemilik file, jangan memperbaiki validasi bisnis backend di UI.
- **A5 Chokro — M4.1, D2.1, D2.3, closeout G2:** siapkan protokol/harness M4.1 dan workload 1.000 ulasan D2.3, catat hardware, versi, tahap latensi, cold/warm, dan batas target sebelum mengukur. Minta bundle/checksum pada A2; pengukuran dua model dan klaim NFR aktual menunggu bundle serta lingkungan siap. Mulai prasyarat deployment D2.1, tetapi HTTPS eksternal menunggu host/domain yang dipilih. Untuk G2, setelah bundle terpasang, ulangi `check_worker` dan smoke model nyata; minta A4 memeriksa tampilan versi dan A1 mencatat hasil.

**Dependensi yang masih berlaku per 2026-12-01:** M4.1, M4.2, dan M5 sudah selesai; tidak perlu menunggu urutan model itu. Q2.1 membutuhkan responden yang setuju; D2.1 membutuhkan host/domain deployment yang dipilih; D2.3 membutuhkan workload 1.000 ulasan dan environment pengukuran; D2.4 menunggu bukti NFR aktual, termasuk pemantauan tujuh hari; Q2.2 menunggu review A1 dan bukti `model_version` pada detail admin. Task mandiri lain dapat dikerjakan paralel; catat blocker spesifik bila dependency belum siap.

### Sprint 3: Evaluation & Deployment — **berjalan; gate G2 tertutup 2026-12-01**

Urutan wajib model: M4.1 → M4.2 (freeze) → M5 (test dibuka hanya setelah freeze).

| ID | Pemilik | Output | Status |
|---|---|---|---|
| M4.1 | A5 | `reports/experiments/resource-benchmark.md`: p95 inference dan RSS worker kedua bundle (CPU) | [x] — 2026-12-01: kedua bundle 95/95 job valid; p95 inference dan VmHWM memenuhi ambang. Batas/beda metode tercatat di laporan. |
| M4.2 | A2 | `reports/experiments/model-selection.md`, tag freeze dengan hash config/bundle | [x] — 2026-12-01: `indobert-m23` dibekukan sebelum test pada `m4.2-freeze-indobert-m23`; config dan bundle ditelusuri lewat hash. |
| M5 | A2 | Evaluasi test kedua model, confusion matrix, error analysis, laporan eksperimen | [x] — 2026-12-01: 400 test gold untuk kedua model; metrik dan confusion matrix/error analysis ada di `reports/experiments/test-results.md`/`.json`. |
| D2.1 | A5 | Deployment HTTPS, settings produksi, probe uptime | [ ] |
| D2.2 | A3 | Backup `pg_dump` dan restore pada database uji | [x] — 2026-12-01: `docs/backup-restore.md` dibuat; `pg_dump` dijalankan (107 KB), restore ke `hotelins_restore_test` (exit 0), 20 tabel dan row count identik, DB uji dihapus setelah verifikasi. |
| D2.3 | A5 | Benchmark NFR-03 (1.000 ulasan) per tahap dan end-to-end, p95 submit/dashboard | [ ] |
| D2.4 | A1 | `reports/testing/nonfunctional.md`: NFR-01–08, hasil gagal ditulis gagal | [ ] |
| Q1.3 | A1 | Black-box final, retest perbaikan | [ ] |
| Q1.4 | A3 | Regresi backend: auth, CSRF, XSS, akses admin, constraint DB, impor edge case | [x] — 2026-12-01: `tests/integration/test_backend_regression.py` 39/39 lulus setelah fixture mengirim mapping dan assertion memakai field schema `accepted`/`invalid`; suite `apps tests` 154 ditemukan, satu real-model opt-in skip. Ruff check/format lulus. |
| Q2.1 | A1 | UAT-01–10 dengan responden (rencana awal) | [—] Dikeluarkan dari scope aktif pada 2026-12-11 sesuai arahan dosen yang disampaikan pengguna; tidak dilaksanakan dan tidak diklaim lulus. |
| Q2.2 | A4 | Responsif 360/1366 px, keyboard, usability, bukti screenshot | [~] — 2026-12-01: bukti mesin publik+admin shell lulus (`reports/testing/usability.md`, `q22-*-evidence.json`, screenshot); sidebar U2/U3.2 diaktifkan. **Belum `[x]`**: review A1 dan verifikasi `model_version` hasil nyata pada detail admin; `check_worker` kini ready, tetapi bundle hanya dipasang di worker. |

**Gate G3 (revisi scope 2026-12-11):** model dibekukan berdasarkan validation dan benchmark sebelum test dibuka, dengan metrik test dapat ditelusuri ke hash/config; hasil FR dan usability yang relevan terdokumentasi; deployment HTTPS terverifikasi dari luar host, backup/restore teruji, NFR terukur dan dilaporkan jujur. UAT responden bukan kriteria gate setelah perubahan scope.

**Status 2026-12-01: G3 belum tertutup.** Bukti M4.1/M4.2/M5 dan D2.2 tersedia; Q1.4 lulus. Readiness lokal HTTP 200 dan `check_worker` ready tidak membuktikan deployment HTTPS eksternal atau kesiapan G3. Pekerjaan manual yang tersisa:

- **A1 — Q1.3:** jalankan/retest FR black-box yang belum tercatat dan perbarui `reports/testing/fr-execution.md`; bedakan hasil otomatis dari UAT.
- **A1 — Q2.1:** dikeluarkan dari scope aktif pada 2026-12-11. Jangan membuat `reports/testing/uat.md` atau mengisi hasil seolah UAT telah dijalankan.
- **A4 + review A1 — Q2.2:** minta review usability; submit satu ulasan sintetis melalui aplikasi lokal, tunggu worker sampai selesai, lalu buka detail admin dan catat `model_version=indobert-m23` serta tujuh aspek. Ambil bukti screenshot. Bundle model hanya terpasang ke service worker, jadi jangan menjalankan smoke model dari service web.
- **A5 — D2.1:** pilih host/domain yang disetujui, deploy dengan TLS, lalu verifikasi sertifikat dan `/health/ready/` dari perangkat/jaringan di luar host. Stack lokal yang hanya bind ke `127.0.0.1` bukan bukti HTTPS eksternal.
- **A5 — D2.3:** jalankan workload 1.000 ulasan dan ukur submit/queue, inference, penyimpanan, render/dashboard, serta end-to-end; catat hardware, model, cold/warm, dan p95 terhadap target NFR-03 3 detik. Benchmark resource 95 job M4.1 tidak menggantikan pengukuran ini.
- **A1 — D2.4:** rangkum bukti NFR-01–08 di `reports/testing/nonfunctional.md`, termasuk hasil gagal/parsial apa adanya; NFR-05 baru dapat dinilai setelah pemantauan tujuh hari.

Jangan tutup G3 bila bukti tersebut belum tersedia; bila presentasi mendahului penyelesaian, nyatakan butir yang masih parsial dan blocker-nya.

### Sprint 4: Paper & Final Delivery

| ID | Pemilik | Output | Status |
|---|---|---|---|
| AC1.1 | A1 | `docs/contributions.md`: satu baris per task/PR (tanggal, ID, output, tes) | [~] |
| AC1.2 | Semua | Bagian artikel (tabel di bawah), ditulis sendiri oleh anggota | [ ] |
| AC1.3 | A1 | Peer-review internal, evaluasi diri tim, format IEEE A4, PUEBI, verifikasi referensi | [ ] |
| R1.1 | A3 | README final dan uji jalan dari clean checkout termasuk pengambilan bundle | [ ] |
| R1.2 | A1 | ZIP `NIM_Kelompok_Judul Tugas`, checklist pengumpulan, artikel DOCX/PDF | [ ] |
| R1.3 | Semua | Rehearsal demo; setiap anggota menjelaskan modul dan kontribusinya | [ ] |

| Bagian artikel | Penulis |
|---|---|
| Introduction, sintesis Literature Review dari matriks AC0.2 | A1 (setiap anggota menyumbang ringkasan dua artikel yang dibacanya) |
| Methodology: dataset, kualitas data; Results: verifikasi metrik dan evaluasi perangkat lunak yang tersedia (FR/NFR; tanpa klaim UAT) | A1 |
| Methodology: preprocessing, TF-IDF + LR, IndoBERT, eksperimen, metrik; Results: hasil dan error analysis model | A2 |
| Methodology: arsitektur sistem, backend, database | A3 |
| Methodology: mockup/UI dan alur pengguna; Results: usability; Conclusion and Further Works | A4 |
| Methodology: integrasi ML, worker, analitik, deployment; Results: benchmark resource dan operasional | A5 |
| References | A1 mengelola; setiap penulis bertanggung jawab atas rujukan di bagiannya |

**Gate G4:** artikel IEEE final DOCX/PDF dengan enam bagian, aplikasi berjalan dari clean checkout, hasil evaluasi, dokumentasi, bukti kontribusi, dan ZIP lengkap.

### Matriks anggota × sprint

| Anggota | Sprint 0 | Sprint 1 | Sprint 2 | Sprint 3 | Sprint 4 | Total teknis |
|---|---|---|---|---|---|---|
| A1 Guna | M1.1 (1,0); AC0.1 koord (0,5) | M1.2, Q1.1, M3.2 (2,25); AC0.2 koord | I3.3, Q1.2 (1,5) | Q1.3, D2.4; Q2.1 dikeluarkan dari scope aktif 2026-12-11 | AC1.3, R1.2 koord; tulis artikel | Estimasi awal 6,5 HO + 3,0 koordinasi; revisi beban belum dihitung |
| A2 Agung | F2, M2.1 (1,25) | M1.3, M3.1, M2.2 (3,5) | M1.4, M2.3, M3.3 (2,25) | M4.2, M5 (2,0) | Tulis artikel | 9,0 HO + waktu tunggu GPU |
| A3 Udhena | F1 (1,5) | B1.1, B2.1 (3,0) | B1.2, B3, I3.1 (3,5) | Q1.4, D2.2 (1,25) | R1.1 (0,5); tulis artikel | 9,75 HO |
| A4 Gek | F3 (1,5) | U1, U3.1 (2,5) | U2, U3.2, B2.2 (3,5) | Q2.2 (1,5) | Tulis artikel | 9,0 HO |
| A5 Chokro | D1.1, I1.1 (1,5) | I1.2, I2.1 (3,0) | I1.3, I2.2, D1.2, I3.2 (3,25) | M4.1, D2.1, D2.3 (2,25) | Uptime; tulis artikel | 10,0 HO |

Semua anggota juga mengerjakan AC0.2 (0,5 HO), AC1.2 (sekitar 1,5 HO), dan cadangan Sprint 3 (sekitar 1 HO; A1 triase/retest, A2–A5 perbaikan modul). Review silang dilakukan bila perubahan menyentuh kontrak/modul bersama atau pemilik meminta bantuan; tidak ada target jumlah review PR.

## 7. Katalog 24 tugas asli

Catatan: kolom reviewer di bagian ini adalah **saran** untuk pemeriksaan silang, bukan syarat selesai atau merge. Status terkini ada di bagian 6.

`DoD umum`: output tersedia; pemilik menjalankan dan mencatat tes/check yang relevan; CI lulus bila tersedia; tidak ada secret/data mentah baru; dan task diperbarui dengan bukti singkat pada bagian 6. Review silang diminta untuk perubahan lintas modul, kontrak, migration, atau area berisiko. Tugas induk selesai hanya bila seluruh subtugasnya selesai. Kesulitan: R rendah, S sedang, T tinggi.

| ID | Tugas | Pemilik induk (subtugas lain) | Reviewer (saran) | Sprint | Kesulitan | Effort | Dependensi |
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
| Q2 | Usability; UAT responden dikeluarkan dari scope aktif 2026-12-11 | A4 (review A1) | A1 | S3 | S | Estimasi awal 2,5; revisi beban belum dihitung | I3 |
| D2 | NFR dan deployment | A5 (D2.2: A3; D2.4: A1) | A3 (D2.2: A5; D2.3: A2) | S3–S4 | T | 2,5 | D1, I3; rilis final: M4.2 |
| AC0 | Referensi, template, kalender, repository | A1 | A4 | S0–S1 | R | 0,75 + 0,5/anggota | - |
| AC1 | Artikel dan bukti kontribusi | A1 (penulis semua anggota) | Semua anggota | S0–S4 | S | 0,75 koord + 1,5/anggota | AC0, M5, Q1, Q2, D2 |
| R1 | Rilis dan paket pengumpulan | A1 (R1.1: A3) | A5 (R1.1: A2; R1.2: A4) | S4 | R | 1,0 | Q1, Q2, D2, AC1 |

### Spesifikasi, output, dan DoD per tugas

**Fondasi dan kontrak**

- **F1.** File: `manage.py`, `config/`, `apps/*/__init__.py`, `requirements/base.*`, `requirements/dev.*`, `.gitignore`, `.gitattributes`, `.github/workflows/ci.yml`, `README.md`. Output: skeleton lima app, lock dependencies, CI PostgreSQL, routes namespace, health web. DoD: Django check dan test discovery berhasil pada clean environment; Ruff lulus; CI memakai PostgreSQL; folder app tersedia bagi seluruh anggota; `.gitignore` mengecualikan dataset, model, `.env`, data turunan.
- **F2.** File: `ml/schema.py`, `ml/inference.py` (interface), `ml/tests/test_contract.py`. Output: enum tujuh aspek/empat kelas, interface predictor, fixture tujuh hasil. DoD: keluaran kurang/lebih/duplikat aspek atau polaritas asing ditolak; paket dapat diimpor tanpa Django; fake predictor hanya di tests.
- **F3.** File: `templates/base.html`, `static/css/tokens.css`, `static/vendor/`, `docs/ui-map.md`. Output: layout publik/admin, warna dengan teks, daftar 14 halaman dan semua state. DoD: desktop 1366 px serta seluler 360 px terbaca; keyboard/form label diuji; angka fixture diberi label demo.
- **D1.** File: `Dockerfile`, `compose.yaml`, `compose.dev.yaml`, `.dockerignore`, `.env.example`, `docker/`, bagian quickstart README. Output: stack sesuai bagian 9. DoD: clean build, migrasi satu kali, seed idempotent, web dapat diakses, volume DB bertahan setelah down/up, worker tanpa model melaporkan not-ready tanpa menghabiskan job, bundle nyata termuat read-only; diuji pada dua laptop anggota.

**Data dan machine learning**

- **M1.** File: `ml/data.py`, `ml/tests/test_data.py`, `data/manifests/`, `reports/data-quality.md` (A1); `ml/preprocessing.py`, `ml/train_baseline.py`, `ml/configs/baseline.json`, loader baseline di `ml/inference.py` (A2). Output: hash sumber, exclusions, data turunan, laporan kualitas, baseline bundle dan adapter siap integrasi. DoD: raw tidak berubah; duplikat internal dan overlap train–gold dikeluarkan sesuai RULES; train identik yang diketahui menjadi 2.478 sebelum kebijakan normalized tambahan; vectorizer fit train saja; repeat run seed sama mereproduksi hasil pada environment yang sama; bundle dapat di-load dan menghasilkan tujuh output tanpa menunggu M4.
- **M2.** File: `ml/train_indobert.py`, `ml/configs/indobert.json`, `requirements/train.*`, adapter IndoBERT, `reports/experiments/compute-plan.md`. Output: satu encoder/tujuh head, konfigurasi, learning logs, checkpoint terpilih via validation. DoD: split sama dengan baseline; loss empat kelas termasuk tidak disebut; tokenizer/max_length/revision tercatat; truncation rate dilaporkan; bundle dapat dimuat offline.
- **M3.** File: `ml/evaluate.py` (A2), `ml/tests/test_metrics.py` (A1), `reports/experiments/`. Output: evaluator tunggal untuk kedua model, konfigurasi terbaik tiap model menurut validation, perbandingan validation. DoD: tujuh macro-F1 empat kelas, mean antar-aspek, support dan confusion matrix; label kosong/zero support diuji dengan nilai hitung manual; belum menjalankan evaluasi test; raw validation predictions tersedia sebagai artefak privat.
- **M4.** File: `ml/inference.py`, `artifacts/models/<version>/`, `reports/experiments/resource-benchmark.md` (A5), `reports/experiments/model-selection.md` (A2). Output: checksum bundle, manifest, latensi/RAM CPU, model terpilih. DoD: output kontrak valid, missing/corrupt bundle gagal jelas, tidak download/train saat request/startup, keputusan mengikuti kriteria bagian 3 dan dibekukan sebelum M5.
- **M5.** File: `reports/experiments/test-results.*`, artefak predictions privat. Output: metrik test kedua model, pembahasan error/keterbatasan. DoD: hash/config sesuai kandidat beku, tujuh confusion matrix per model, support/zero-support dilaporkan, tidak tuning atau memilih ulang model dari test.

**Backend, konten, dan UI**

- **B1.** File: `apps/accounts/`, `apps/reviews/models.py`, `services.py`, `api.py`, `api_urls.py`, `apps/analysis/models.py`, `apps/analysis/services.py` (`enqueue_review`), migrations/tests. Output: login/logout, CRUD, validasi, idempotensi, versioning, schema penyimpanan hasil, enqueue atomik, API ulasan. DoD: password hashed, publik dilarang menulis admin API, CSRF diuji, double submit tidak menggandakan review, edit invalidasi hasil dan mengganti job, PATCH konflik version 409. Tidak menunggu worker I1.
- **B2.** File: `apps/hotels/models.py`, migrations, `management/commands/seed_hotel.py` (A3); `apps/hotels/forms.py`, `views.py`, `urls.py`, `templates/dashboard/hotel*` (A4). Output: profil satu hotel, fasilitas, jenis kamar, galeri asset key, seed. DoD: seed idempotent; perubahan admin tampil di publik; data detail mockup terwakili; tidak ada booking; aset memiliki sumber.
- **B3.** File: `apps/reviews/imports.py`, `exports.py`, `filters.py`, API/tests. Output: importer CSV/JSON/JSONL dengan preview/commit, ImportBatch, ekspor dan filter. DoD: batas ukuran/baris, hotel mismatch, duplikasi dan baris invalid ditangani; ekspor aman dari formula spreadsheet; tidak mengimpor label sebagai prediksi; hitungan batch konsisten.
- **U1.** File: `templates/public/`, `static/css/public.css`, `static/js/reviews.js`, view halaman publik/tests. Output: Beranda, Tentang, Jenis Kamar, Ulasan, Berikan Ulasan. DoD: data dari DB, semua filter sesuai kontrak, validasi client/server, submit tidak menunggu model, nama anonim dan tanggal tidak diketahui benar; responsif/keyboard lulus.
- **U2.** File: `templates/accounts/`, `templates/dashboard/reviews/`, `templates/dashboard/imports/`, view halaman dan JS terkait. Output: login, manajemen/detail ulasan, upload/preview/progres/unduh. DoD: CRUD lengkap, tujuh aspek dan pending/failed terlihat, pagination/filter benar, retry hanya untuk admin.
- **U3.** File: `templates/dashboard/analytics/`, `apps/analytics/views.py`, `urls.py`, `static/css/dashboard.css`, `static/js/charts.js`. Output: Dashboard, Analisis Sentimen, Analisis Aspek, Indikasi Keluhan. DoD: tujuh aspek lengkap, satuan/penyebut jelas, filter konsisten, empty/error/loading states, angka berasal dari endpoint; tidak ada grafik tren palsu.

**Integrasi dan analitik**

- **I1.** File: `apps/analysis/jobs.py`, `worker.py`, management commands `run_absa_worker`, `check_worker`, `reanalyze_reviews`, tests. Output: lease/retry, tujuh hasil atomik, reanalysis versi aktif. DoD: claim concurrent aman; crash/restart recover; stale completion setelah edit ditolak; delete saat inference aman; tidak ada row lock selama inference; fake predictor hanya di test.
- **I2.** File: `apps/analytics/services.py`, `api.py`, `api_urls.py`, tests. Output: summary, aspects, sentiment-by-rating, trends, complaints. DoD: rumus RULES terbukti pada fixture hitung manual, rating tidak terduplikasi akibat JOIN tujuh aspek, null denominator, unknown date, pending, dan model version teruji.
- **I3.** File: `tests/integration/test_review_flow.py` (A3), `test_worker_flow.py` dan skrip smoke (A5), `reports/testing/integration.md` (A1). Output: submit/impor, DB, worker nyata, hasil, dashboard. DoD: edit/retry/delete memperbarui agregasi, semua 14 halaman terhubung, model version terlihat admin, tidak ada fixture aktif di mode final; bug blocking diperbaiki pemilik modul dan diuji ulang A1; rerun targeted setelah M4.2.

**Verifikasi, deployment, dan akademik**

- **Q1.** File: `docs/rtm-matrix.md`, `reports/testing/test-plan.md`, `reports/testing/functional.md` (A1); test regresi backend (A3). Output: FR-01–13 ke route/modul ke T-01–19 ke hasil/bukti. DoD: semua kebutuhan memiliki uji positif/negatif relevan; status gagal/tidak diuji tidak ditulis lulus.
- **Q2 (revisi scope 2026-12-11).** File aktif: `reports/testing/usability.md` dan `docs/ui-map.md` (A4, review A1). Output: uji mobile/keyboard dan temuan yang benar-benar diperiksa. UAT-01–10 serta `reports/testing/uat.md` adalah rencana awal yang dikeluarkan dari scope aktif; tidak ada kewajiban merekrut responden atau membuat hasil UAT. Masalah blocking yang ditemukan tetap dicatat dan diuji ulang.
- **D2.** File: `docs/deployment.md`, konfigurasi produksi, `reports/testing/benchmarks/` (A5), `docs/backup-restore.md` (A3), `reports/testing/nonfunctional.md` (A1). Output: URL HTTPS, bukti NFR-01–08, benchmark 1.000 ulasan, backup/restore dan uptime. DoD: DEBUG off, DB tidak publik, worker survive restart, restore diuji, missing model gagal jelas, hasil NFR-03 dilaporkan jujur; gagal target harus diselesaikan atau memperoleh revisi resmi.
- **AC0.** File: `docs/literature-matrix.md`, `docs/submission-checklist.md`, `docs/contributions.md`, `.github/pull_request_template.md`. Output: repository dan papan kerja, template resmi, deadline kalender, minimal 10 artikel kredibel dengan DOI/link serta gap, koreksi lima referensi lama. DoD: setiap anggota membaca minimal dua artikel dan memeriksa metadata/klaim; izin penggunaan dataset dicatat; template sesuai dosen.
- **AC1.** File: `Tugas Kelompok 2/`, `docs/contributions.md`, `reports/`. Output: artikel IEEE A4 DOCX/PDF berbahasa Indonesia sesuai PUEBI, peer-review anggota, evaluasi diri tim, catatan presentasi. DoD: enam bagian RTM lengkap, hasil dapat ditelusuri ke eksperimen, format/similarity/aturan AI dipenuhi sesuai pemeriksaan resmi, semua anggota dapat menjelaskan pekerjaannya.
- **R1.** File: README final, release manifest, arsip final. Output: tag rilis, paket `NIM_Kelompok_Judul Tugas.zip` (NIM pengumpul dikonfirmasi pada AC0.1), instruksi run/model, artikel dan bukti kontribusi. DoD: orang lain berhasil menjalankan dari clean checkout; secret tidak ikut; model/data distribusi mengikuti izin; seluruh anggota memverifikasi demo.

## 8. Beban kerja, dependensi, dan pemetaan RTM

### Evaluasi keseimbangan beban

| Anggota | Teknis | Koordinasi | Tugas induk | Kompleksitas dan risiko |
|---|---|---|---|---|
| A1 Guna | 6,5 HO | 3,0 HO | 6 (I3, Q1, Q2, AC0, AC1, R1) | Rendah–sedang; bergantung pada build integrasi tepat waktu |
| A2 Agung | 9,0 HO | - | 6 (F2, M1–M5) | Tinggi; GPU, waktu training, freeze sebelum test |
| A3 Udhena | 9,75 HO | - | 4 (F1, B1, B2, B3) | Tinggi; transaksi, migrations, impor |
| A4 Gek | 9,0 HO | - | 4 (F3, U1, U2, U3) | Sedang; 14 halaman, banyak state UI |
| A5 Chokro | 10,0 HO | - | 4 (D1, D2, I1, I2) | Tinggi; konkurensi worker, deployment, NFR |

Estimasi beban awal (sebelum perubahan scope 2026-12-11): enam tugas A1 sebagian besar berupa QA dan koordinasi, sedangkan empat tugas A5 memuat konkurensi dan operasi. Beban teknis A2–A5 berada pada rentang 9,0–10,0 HO (selisih sekitar 10%). A1 semula dialokasikan 6,5 HO teknis (`ml/data.py` + tests, fixture metrik, test plan, integrasi/black-box/UAT) dan 3,0 HO koordinasi. Q2.1/UAT kini dikeluarkan dari scope aktif; angka beban historis ini belum dihitung ulang.

Pengalihan yang dilakukan untuk menyeimbangkan beban:

- Dari A2: validasi dataset/manifest (ke A1, termasuk data quality, bukan core ML), fixture uji metrik independen (A1), benchmark resource CPU (A5), integrasi bundle ke worker (A5). A2 tidak memegang UI, schema DB, atau Docker.
- Dari A5: UI analitik dan layar admin (A4), schema penyimpanan hasil dan `enqueue_review` (A3), backup/restore (A3), penyusunan laporan NFR (A1). Docker dipecah: fondasi di Sprint 0, finalisasi di Sprint 2, deployment di Sprint 3.
- Dari A3: form/view/template hotel (A4), verifikasi integrasi manual dan laporan (A1).

Ketimpangan yang tersisa dan mitigasinya:

1. A5 tertinggi (10,0 HO) dengan risiko operasional. Mitigasi: A3 membantu D1.2 bagian Django/DB melalui review; A2 memverifikasi bundle di container. Jika pada pertengahan Sprint 2 D1.2 tertinggal, bagian quickstart README dan skrip init dipindah ke A3 melalui PR dokumentasi.
2. A2 memiliki risiko waktu tunggu GPU di luar HO. Mitigasi: M2.1 memeriksa GPU di Sprint 0; training berjalan paralel dengan pekerjaan lain; jika M3.3 tertinggal, A1 boleh menyusun tabel dan visual laporan dari output evaluator yang sudah ada (bukan training, tuning, atau memilih model).
3. A3 memegang jumlah task backend tertinggi. Mitigasi: minta bantuan pemilik terkait bila ada blocker lintas modul; review silang diprioritaskan untuk perubahan kontrak atau risiko tinggi.

Evaluasi ulang beban pada setiap gate sprint. Tugas yang belum dimulai boleh dipindah bila seorang anggota menjadi bottleneck, kecuali core ML tidak dipindah ke A1.

### Dependensi dan jalur kritis

- Jalur kritis aplikasi: AC0.1 (repository siap) → F1 → B2.1 → B1.1 → I1.2; cabang F2 → M1.1 → M1.3 → M1.4 bergabung di I1.3/D1.2 → I3 → Q1.3/Q2/D2 → R1.
- Jalur penelitian: F2 → M1.1 → M1.3/M2.2 → M2.3/M3.3 → M4.1 → M4.2 (freeze) → M5 → AC1 → R1.
- Yang boleh paralel sebelum dependensi siap: template dengan fixture berlabel, evaluator dengan target buatan, adapter dengan fixture kontrak, query agregasi dengan test DB, skeleton worker tanpa job.
- Yang harus menunggu: migrasi FK antar-app, write review+job, pemakaian model nyata, agregasi hasil nyata, pengujian end-to-end, klaim performa, evaluasi test, penulisan hasil akhir.
- Dependensi diselesaikan pada tingkat subtugas. Q1.1 tidak menunggu I3; AC1.1 dimulai sejak awal, sedangkan finalisasi AC1 menunggu evaluasi. D2.4 laporan awal diperbarui setelah uptime tujuh hari tersedia sebelum AC1/R1 selesai.
- A1 menyediakan repository dengan commit pembuka minimal melalui antarmuka GitHub dan mengaktifkan aturan PR; seluruh file proyek masuk melalui PR F1. AC0.1 bagian required CI difinalisasi setelah F1. F1 hanya menunggu repository tersedia, bukan seluruh AC0.1.
- Dependensi internal: M1.3 menunggu M1.1/F2; M1.4 menunggu M1.3; M2.2 menunggu M1.1/F2, M2.3 menunggu M2.2; M3.1 dan M3.2 dapat paralel dari kontrak metrik, M3.3 menunggu keduanya serta M1.3/M2.3; M4.2 menunggu M4.1/M3.3; M5 menunggu M4.2. I3.3 menunggu I3.1/I3.2 dan seluruh UI/API nyata. Tidak ada ketergantungan balik dari subtugas awal ke finalisasi induknya.

### Risiko integrasi

| Titik integrasi | Penyedia → pengguna | Risiko | Mitigasi |
|---|---|---|---|
| Enum dan interface predictor | A2 → A1, A3, A5 | Definisi label berbeda | F2 merged lebih dulu; perubahan hanya via RULES + contract test |
| Schema analysis | A3 → A5, A4 | Worker menulis kolom yang tidak sesuai | B1.1 direview A5; perubahan schema dibuat A3 sebagai migration baru |
| Bundle model | A2 → A5 | Bundle tidak termuat di container | M1.4 di hari pertama Sprint 2; A2 verifikasi di D1.2 |
| Field API/analitik | A3, A5 → A4 | UI memakai field fiktif | Fixture mengikuti RULES bagian 6; B1.2/I2.2 direview A4 |
| Route halaman vs API | A4 ↔ A3/A5 | Konflik edit `urls.py` | Pemisahan `urls.py`/`views.py` dan `api_urls.py`/`api.py` |
| Base layout dan tokens | A4 → semua UI | Konflik layout | Hanya A4 mengubah `base.html`/tokens; permintaan lain via issue |
| Compose dan env | A5 ↔ A3 | Settings tidak cocok env | `.env.example` direview A3 |
| Freeze model | A5, A2 → M5 | Test dibuka sebelum seleksi | M4.2 merged menjadi syarat M5 |

## 9. Rencana Docker dan operasi

Bagian ini spesifikasi untuk D1/D2. Dockerfile, Compose, environment example, dan command Django di bawah belum diimplementasikan pada saat dokumen ini dibuat. Pemilik utama A5; A3 membantu integrasi Django/DB; A2 memastikan bundle dapat dimuat worker.

### Layanan dan startup

| Service | Proses | Dependensi | Penyimpanan/port |
|---|---|---|---|
| `db` | PostgreSQL 17 | Tidak ada | Named volume `postgres_data:/var/lib/postgresql/data`; tanpa host port default |
| `init` | `migrate --noinput`, lalu `seed_hotel` idempotent | db healthy | Satu image aplikasi; sekali jalan, exit 0; tidak membuat admin/default password |
| `web` | Gunicorn `config.wsgi:application` | init sukses | Host `127.0.0.1:8000`; static dibangun dalam image; tidak memuat model |
| `worker` | `python manage.py run_absa_worker` | init sukses | Model bind mount read-only `/models`; tanpa host port |

Gunakan dependency `service_healthy` untuk DB dan `service_completed_successfully` untuk init. web/worker restart `unless-stopped`, init tidak restart terus-menerus. Pada deployment tiap rilis, jalankan init/migration secara eksplisit sebelum mengganti proses web/worker; jangan berasumsi container init lama otomatis berjalan ulang.

Healthcheck DB: `pg_isready`. Web `/health/live/` hanya proses hidup; `/health/ready/` memeriksa koneksi DB dan schema siap, tidak memerlukan model. Worker `check_worker` memeriksa heartbeat lokal baru, koneksi DB, manifest/model berhasil dimuat. Missing model membuat worker menunggu dengan backoff dan not-ready, tidak claim job; UI menunjukkan antrean menunggu. Setelah memasang bundle, restart worker dan verifikasi healthy. Tidak ada fallback prediksi palsu.

Gunakan satu worker, batch satu review terlebih dahulu. Pengoptimalan batch hanya jika benchmark membuktikan perlu, tanpa mengubah kontrak publik.

### Volume, build, dan dependensi

- `postgres_data` satu-satunya named volume wajib. `docker compose down` mempertahankannya; `down -v` menghapus data dan bukan prosedur rutin.
- `${MODEL_HOST_DIR}` default `./artifacts/models`, mounted read-only ke `/models`; `MODEL_VERSION` memilih subfolder immutable. Tidak memount dataset ke web/worker.
- Training lokal/offline membaca `Datasets/`, menulis `data/processed/` dan `artifacts/`; GPU training di luar stack aplikasi. Tidak ada GPU requirement bagi laptop anggota lain.
- `compose.dev.yaml` memilih Dockerfile target `development` (base+dev requirements), me-mount source ke `/app`, dan menjalankan Django runserver; worker direstart setelah perubahan Python karena tidak ada hot reload worker. Base `compose.yaml` memakai target `runtime`. Dependencies diinstal di `/opt/venv`, sehingga source mount tidak menutupnya.
- Build context mengecualikan `.git`, `.env`, dataset, laporan awal/final, processed data, model, notebook output, cache, dan test artifacts. Salin kode, lockfile, static vendor, dan template yang diperlukan saja.
- Compile static saat image build dengan settings build yang tidak mengakses DB/secret produksi; serve via WhiteNoise. Tidak ada media upload runtime atau media volume pada scope awal.
- Base image Python 3.12 slim dan PostgreSQL 17 dipin digest pada D1. Image aplikasi menjalankan user non-root. Train requirements terpisah agar Torch tidak masuk image baseline; bila IndoBERT dipilih, image inference tambahan memakai lock subset inference yang dicatat, tetap satu image aplikasi untuk web/worker/init pada rilis itu.
- Konfigurasi dev/CI/prod harus memakai schema PostgreSQL sama. SQLite tidak menjadi pengganti test concurrency.

### Environment variables target

| Variabel | Default contoh development | Aturan |
|---|---|---|
| `DJANGO_SETTINGS_MODULE` | `config.settings.dev` | Produksi wajib `config.settings.prod` |
| `DJANGO_SECRET_KEY` | placeholder kosong | Dibuat lokal, tidak masuk Git; produksi gagal start bila kosong |
| `DJANGO_DEBUG` | `1` | Produksi wajib `0` |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Produksi hostname eksplisit |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `http://localhost:8000,http://127.0.0.1:8000` | Produksi origin HTTPS eksplisit |
| `POSTGRES_DB` | `hotelins` | Nama DB |
| `POSTGRES_USER` | `hotelins` | Role aplikasi dev; produksi privilege terbatas |
| `POSTGRES_PASSWORD` | placeholder kosong | Dibuat lokal; Compose menolak kosong |
| `DB_HOST`, `DB_PORT` | `db`, `5432` | Internal network Compose |
| `MODEL_HOST_DIR`, `MODEL_DIR` | `./artifacts/models`, `/models` | Host path vs container path |
| `MODEL_VERSION` | `baseline-v1` | Harus cocok manifest; contoh nama, bukan model tersedia |
| `ABSA_POLL_SECONDS` | `2` | Worker idle polling |
| `ABSA_LEASE_SECONDS` | `300` | Recovery processing job kedaluwarsa |
| `ABSA_MAX_ATTEMPTS` | `3` | Batas retry otomatis per versi ulasan |
| `IMPORT_MAX_BYTES`, `IMPORT_MAX_ROWS` | `10485760`, `10000` | Validasi server dan UI |
| `LOG_LEVEL` | `INFO` | Jangan log raw text/password/token |

Settings menetapkan `USE_TZ=True`, simpan UTC, tampilkan Asia/Makassar. Proxy HTTPS hanya dipercaya dari ingress terkonfigurasi. `.env.example` menjelaskan cara menghasilkan secret; tidak berisi kredensial yang bisa dipakai masuk.

### Command target setelah D1 dan command terkait tersedia

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Isi secret, password DB, dan versi/path model sesuai README.
docker compose -f compose.yaml -f compose.dev.yaml up --build -d
docker compose -f compose.yaml -f compose.dev.yaml exec web python manage.py createsuperuser
docker compose -f compose.yaml -f compose.dev.yaml ps
docker compose -f compose.yaml -f compose.dev.yaml logs --tail=100 web worker
docker compose -f compose.yaml -f compose.dev.yaml exec web python manage.py check
docker compose -f compose.yaml -f compose.dev.yaml exec web python manage.py test apps ml.tests tests.integration
docker compose -f compose.yaml -f compose.dev.yaml exec web python manage.py makemigrations --check --dry-run
docker compose -f compose.yaml -f compose.dev.yaml exec web python -m ruff check .
docker compose -f compose.yaml -f compose.dev.yaml exec web python -m ruff format --check .
# Setelah perubahan Python worker:
docker compose -f compose.yaml -f compose.dev.yaml restart worker
docker compose -f compose.yaml -f compose.dev.yaml down
# Demo dengan image runtime dan tanpa bind mount source:
docker compose up --build -d
```

Command Ruff/test di atas memakai override development; tooling dev tidak wajib ada di image produksi. `createsuperuser` hanya dijalankan bila akun belum ada. README D1 harus membuktikan perintah ini setelah implementasi, termasuk bootstrap model. Command training/evaluation ditentukan pada RULES; eksekusinya tidak menjadi bagian startup Compose.

D2 mendokumentasikan backup `pg_dump`, restore pada database uji, penggantian versi model, rollback image+model, dan penanganan migration yang tidak backward-compatible. Backup disimpan di luar volume DB. Tidak perlu Redis, Celery, MinIO, server frontend, atau container training yang selalu hidup.

## 10. Pemetaan RTM, risiko, dan pekerjaan pertama

### Pemetaan RTM final

| Deliverable RTM | Task/bukti |
|---|---|
| Aplikasi Python web dan seluruh fitur laporan progres | F1, B1–B3, U1–U3, I1–I3; Q1 memetakan FR-01–13 |
| Preprocessing, feature engineering, skenario eksperimen/hyperparameter | M1–M3; manifest/config/log reproducible |
| Evaluasi model dan pembahasan | M3/M4/M5; macro-F1 per aspek, confusion matrices, error analysis, resource benchmark |
| Evaluasi perangkat lunak (IK7c; pemetaan RTM awal) | Q1 T-01–19, Q2 UAT-01–10 dan usability, D2 NFR-01–08. Perubahan scope 2026-12-11 mengecualikan pelaksanaan UAT; jangan laporkan sebagai hasil. |
| Deployment | D2; URL dan smoke test dari luar host, backup/restore, uptime |
| IEEE A4 DOCX/PDF, bahasa Indonesia PUEBI, minimal 10 artikel | AC0/AC1; Introduction, Literature Review, Methodology, Results and Discussion, Conclusion and Further Works, References |
| Etika dataset dan akademik, AI/similarity <15% | AC0 (izin dataset), AC1.3 (pemeriksaan resmi), RULES bagian 8 dan 11 |
| Peran dan kontribusi tiap anggota, evaluasi diri tim, peer-review (IK2a/IK2b) | AC1.1 `docs/contributions.md`, AC1.3, semua PR |
| Presentasi dan pemahaman individu (IK7b, IK9b, pertemuan 16) | R1.3 rehearsal; setiap anggota memiliki modul teknis sendiri |
| Arsip akhir `NIM_Kelompok_Judul Tugas` | R1.2 |

Tidak ada target skor ML hasil rekaan. Keberhasilan penelitian berarti eksperimen sah, perbandingan adil, keterbatasan kelas langka dijelaskan, dan hasil dapat direproduksi; IndoBERT tidak wajib mengalahkan baseline. Keberhasilan produk memerlukan FR berfungsi, pengujian tercatat, dan NFR dipenuhi atau revisinya memperoleh persetujuan resmi yang dicatat.

### Risiko proyek

| Risiko | Pemilik | Mitigasi |
|---|---|---|
| Data leakage/label silver | A1 (data), A2 (training) | Immutable source, hash/exclusions, pipeline fit train saja |
| Netral sangat langka/zero support | A2 | Empat kelas tetap, laporkan support, jangan ubah test demi skor |
| GPU tidak tersedia | A2 | Cek di M2.1; gunakan resource bersama; jangan mengklaim eksperimen selesai |
| Worker crash atau stale result | A5 | Job transaksi, lease/token/version, concurrency tests |
| Target NFR-03 tidak tercapai | A5 | Benchmark awal; optimasi berdasarkan bukti; perubahan resmi bila perlu |
| Konflik migration/layout | A3/A4 | Satu pemilik per file; koordinasikan dan minta pemeriksaan pemilik terkait untuk perubahan bersama |
| Integrasi terlambat sehingga QA menumpuk | Semua pemilik | Tes modul sendiri saat dikerjakan; jalankan integrasi pada gate dan catat blocker |
| Deadline/template/hosting belum pasti | A1 (kalender/template), A5 (hosting) | Dicatat pada AC0.1/D2; gunakan roadmap relatif |
| Artikel tidak memenuhi RTM | Semua, koordinasi A1 | Minimal 10 sumber terverifikasi, penulisan anggota, bukti evaluasi nyata |

### Pekerjaan pertama masing-masing anggota (catatan historis)

- **A1 Guna:** AC0.1 (inisialisasi repository, akses, kalender/template), lalu M1.1 validasi dataset dan manifest.
- **A2 Agung:** F2 kontrak `ml/schema.py` dan contract test, lalu M2.1 pemeriksaan GPU.
- **A3 Udhena:** PR bootstrap, lalu F1 skeleton Django, lockfile, dan CI PostgreSQL.
- **A4 Gek:** F3 `base.html`, tokens, vendor Bootstrap/Chart.js, dan `docs/ui-map.md`.
- **A5 Chokro:** D1.1 Dockerfile dan Compose dasar, lalu I1.1 skeleton worker setelah F1/F2 merged.

Semua dapat mulai bersamaan pada hari 1; merge F1 dan F2 lebih dulu sebelum modul saling terhubung.

## 11. Rujukan keputusan teknis

Rujukan diperiksa 25 November 2026; versi patch dikunci saat implementasi, bukan mengikuti `latest`.

- [Django release support](https://www.djangoproject.com/download/).
- [Django installation dan dukungan Python/database](https://docs.djangoproject.com/en/5.2/faq/install/).
- [Django row locking](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-for-update).
- [PostgreSQL versioning](https://www.postgresql.org/support/versioning/).
- [Compose startup dependencies](https://docs.docker.com/compose/how-tos/startup-order/).
- [scikit-learn leakage dan pipeline](https://scikit-learn.org/stable/common_pitfalls.html).
- [IndoBERT model card](https://huggingface.co/indobenchmark/indobert-base-p1).
