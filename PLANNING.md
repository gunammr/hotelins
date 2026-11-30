# Perencanaan implementasi HOTELINS

Tanggal keputusan: 25 November 2026 (Asia/Makassar). Baseline awal mencatat keputusan teknis, restrukturisasi sprint, dan pembagian kerja final. Status implementasi aktual dan bukti terbaru dicatat pada checklist sprint; dokumen ini melanjutkan audit yang telah diterima, bukan hasil eksperimen baru.

**Sprint aktif: Sprint 1 (G0 ditutup 30 November 2026 atas konfirmasi pengguna; lihat "Penutupan G0" untuk keterbatasan dan blocker).** Tanggal mulai dan pemetaan hari kerja ke kalender kuliah ditetapkan pada AC0.1. Ganti baris ini setiap kali gate sprint terpenuhi.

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

Detail kepemilikan per path dan aturan perubahan lintas modul ada di RULES bagian 3. Satu tugas dan satu subtugas hanya memiliki satu pemilik. Pemilik tugas induk bertanggung jawab atas DoD keseluruhan dan menagih subtugas yang dimiliki anggota lain.

### Alur bug dan perbaikan

A1 mencatat bug sebagai GitHub Issue (label `bug`, ID tugas, langkah reproduksi, hasil diharapkan/aktual, severity). Pemilik file terkait memperbaiki melalui PR yang menautkan issue. A1 menguji ulang dan menutup issue hanya setelah lulus. A1 tidak memperbaiki bug modul lain kecuali file miliknya sendiri.

### Workflow GitHub ringkas

Repository privat, `main` hanya berisi kode terintegrasi dan teruji. Branch pendek `feature/<ID>-<topik>`, misalnya `feature/M1.1-dataset-validation`, `fix/<ID>-<topik>`, `docs/<ID>-<topik>`. Semua perubahan melalui PR dengan minimal satu reviewer anggota lain sesuai kolom reviewer bagian 7; merge setelah CI dan pengujian relevan lulus. Aturan lengkap pada RULES bagian 9. A1 memantau progres, bukan reviewer semua PR.

## 6. Struktur sprint dan checklist

Pernyataan bahwa hanya AC0.1 dan M1.1 yang dimulai adalah baseline historis, bukan status terkini. Centang hanya bila DoD terpenuhi dan bukti tersedia; ganti `Bukti: belum ada` dengan PR/commit dan path hasil atau ringkasan command + exit code. Pekerjaan sebagian diberi catatan, tidak dicentang. Format baris: ID, pemilik, reviewer, effort, output dan kriteria terima. Spesifikasi dan DoD tugas induk ada di bagian 7.

### Sprint 0: Project Foundation (hari 1–2)

Tujuan: repository, dataset, kontrak integrasi, dan lingkungan pengembangan siap sehingga setiap anggota dapat memulai modulnya.

- [ ] **AC0.1** A1 Guna, rev A4, 0,5 HO (koordinasi). Repository privat, akses semua anggota, proteksi `main`, 24 issue, dan kalender/template akademik tetap harus dibuktikan. Pembaruan 2026-11-29: `origin/HEAD` menunjuk `main`; PR #3 telah merge ke `main` pada `0c5f79b`, dan dua check `test` pada head PR sukses. `docs/github-issues.md` mencatat 24 issue. Proteksi `main` tercatat aktif pada checklist 28 November, tetapi konfigurasi saat ini belum diverifikasi; undangan/akses anggota dan kalender/template masih memiliki butir terbuka. PR #1/#2 tetap open dan menarget branch lama. AC0.1 belum selesai.
- [ ] **F1** A3 Udhena, rev A5, 1,5 HO. PR bootstrap, fondasi lima app Django, lock requirements, CI PostgreSQL, health endpoints, dan README awal. Bukti: kode terintegrasi lewat PR #3 ke `main`; dua check `test` pada head PR sukses, dan uji Docker lokal terbaru lulus. Review F1 oleh A5 pada commit `15b10bc` tercatat `DISMISSED`; tidak ada approval A5 yang lebih baru pada PR #3. F1 belum dicentang sampai review pemilik/reviewer dan DoD dikonfirmasi.
- [ ] **F2** A2 Agung, rev A5, 1,0 HO. `ml/schema.py`, interface `ml/inference.py`, contract tests. Kode terintegrasi lewat PR #3 ke `main`; 21 test ML lulus pada image dev dan CI PR #3 sukses. PR #1 tetap open dengan base `feature/M1.1-dataset-validation`; review A5 pada commit `15b10bc` tercatat `DISMISSED` dan belum ada approval A5 yang lebih baru. F2 belum dicentang sampai review pemilik/reviewer dan DoD dikonfirmasi.
- [ ] **M2.1** A2 Agung, rev A1, 0,25 HO. Verifikasi akses GPU dan rencana checkpoint. Bukti 2026-11-28: `reports/experiments/compute-plan.md`, RTX 4060 Laptop 8188 MiB menjalankan tensor CUDA (1.0, exit 0) pada Python 3.12.16 dan Torch 2.7.1+cu126. Menunggu PR, review A1 dan merge.
- [x] **M1.1** A1 Guna, rev A2, 1,0 HO. `ml/data.py`, `ml/tests/test_data.py`, `data/manifests/v1.json`: validasi schema, jumlah sumber 2.480/100/400, label, missing value, duplikat/overlap, exclusions, dan hash. Perbaikan parser U+2028 diuji; verifikasi manifest dan ekspor berhasil (exit 0), output 2.478/100/400, satu overlap gold dikecualikan, satu duplikat train, tanpa gold conflict. Hash sumber mentah tidak berubah, manifest terintegrasi melalui PR #28/#3, dan A2 menyetujui hasil pada head PR #3 (`eca8154`). `training_ready=false`; training tetap dilarang sampai syarat tahap berikutnya terpenuhi.
- [ ] **F3** A4 Gek, rev A3, 1,5 HO. `templates/base.html`, `static/css/tokens.css`, vendor manifest, dan `docs/ui-map.md`. PR #3 terintegrasi; preview 360/1366 px dan render template Django diuji (`tests.test_ui_foundation`, 4/4 lulus). Commit `bc06728` memperbaiki kontras; token kini terukur 6.87:1 (`NETRAL`) dan 5.74:1 (`TIDAK_DISEBUT`). Bukti keyboard + overflow 360/1366 2026-11-30: `scripts/a4_ui_evidence.py` exit 0, `reports/testing/a4-ui-evidence.json` `all_pass=true`; checklist `docs/a4-f3-keyboard-checklist.md` terisi. **Siap review A3**; F3 belum dicentang sampai approval A3.
- [ ] **D1.1** A5 Chokro, rev A3, 1,0 HO. Dockerfile/Compose dan operasi DB. Base Python dan PostgreSQL dipin ke digest multi-platform `python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` dan `postgres:17@sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`. Compose config dan build bersih berhasil; uji layanan satu laptop berhasil. Persistensi named volume dibuktikan pada proyek Compose terisolasi, bukan database berjalan. Uji laptop kedua dilaporkan berhasil 2026-11-30 (laporan pengguna, tanpa log A5); review A3/A5 atas perubahan digest belum terverifikasi di repo.
- [x] **I1.1** A5 Chokro, rev A2, 0,5 HO. Worker dan `check_worker` terintegrasi; A2 menyetujui pada PR #3. `tests.test_worker_health` 7 test lulus; worker berjalan tanpa bundle dan `check_worker` melaporkan `model_missing` (exit 1), sesuai status not-ready. Tidak ada fallback prediksi.

**DoD Sprint 0 (gate G0):**

1. Stack dev naik pada dua laptop anggota: db healthy, init exit 0, `/health/ready/` 200, worker melaporkan `model_missing`.
2. CI hijau pada PR: `manage.py check`, `makemigrations --check`, migrate DB bersih PostgreSQL 17, test discovery, Ruff.
3. Contract test `ml.schema` lulus tanpa Django.
4. Manifest v1 merged dengan hitungan dan exclusions yang direview A2; hash raw tidak berubah.
5. `base.html` dan tokens terbaca pada 360 px dan 1366 px dengan fixture berlabel demo.
6. Repository terproteksi, 24 issue + subtugas tercatat, `docs/contributions.md` tersedia, status GPU dan kalender diketahui atau tercatat sebagai blocker.

**Audit lokal 2026-11-28:** pada branch `sprint-0`, commit `cfb4baa` memperbaiki Ruff F841 pada worker (mempertahankan predictor yang dimuat selama worker idle), memformat dua management command, dan menampilkan label DEMO pada preview. Verifikasi lokal: `.\.venv\Scripts\python.exe -B manage.py check` exit 0; `.\.venv\Scripts\python.exe -B manage.py test tests.test_health.HealthEndpointTests` 4 test lulus, exit 0; `.\.venv\Scripts\python.exe -B -S -m unittest discover -s ml/tests -p "test_*.py"` 14 test lulus, exit 0; `.\.venv\Scripts\python.exe -B -m ruff check .` dan `.\.venv\Scripts\python.exe -B -m ruff format --check .` exit 0 (48 file); `docker compose -f compose.yaml -f compose.dev.yaml config --quiet` exit 0. `check_worker` exit 1 dengan `model_missing` yang diharapkan tanpa bundle. Setelah push, [CI run #3](https://github.com/gunammr/hotelins/actions/runs/46152550231) pada commit `32e940f` lulus seluruh langkah (Django check/migrations/tests, ML tests, Ruff); ini adalah CI pada push branch, bukan approval/CI pada PR ke `main`. Docker engine tidak tersedia. Preview statis telah diinspeksi pada 360 px dan 1366 px; blocker dicatat di `docs/contributions.md`. Gate G0 tetap belum terpenuhi: AC0.1, manifest final/review A2, review/merge, runtime Docker pada dua laptop, serta verifikasi keyboard/render Django masih terbuka.

**Pembaruan bukti G0, 2026-11-29:** PR #3 telah merge ke `main` (`0c5f79b`); kedua check `test` pada head PR sukses. Pada laptop ini `docker compose ... config --quiet`, clean build `--no-cache` dengan digest pin, Django check/migration check, 16 test Django, 21 test ML, Ruff check/format, health `/health/live/` dan `/health/ready/` (200/200), serta production-image `manage.py check` lulus. `db` sehat, `init` exit 0, `web`/`worker` hidup. Setelah restart worker, `check_worker` melaporkan `model_missing` (exit 1), status yang diharapkan tanpa bundle. Uji volume terisolasi (proyek `hotelins-persist-check`) mempertahankan `system_identifier` sesudah `down`/`up`; volume uji kemudian dibersihkan. Token warna saat ini lolos rasio kontras yang dicatat pada F3. Build baru dan test berjalan pada container uji; stack interaktif yang sudah hidup tidak direstart. Uji laptop kedua dan uji keyboard manual tetap belum dilakukan.

**Pembaruan bukti G0, 2026-11-30 (laptop kedua):** pengguna (A3) melaporkan uji stack dev pada laptopnya berhasil, dan A5 melakukan hal yang sama pada laptopnya, juga berhasil. Bukti yang tersedia: keterangan pengguna, tangkapan layar percakapan dengan A5 yang memperlihatkan proyek Compose `hotelins` berjalan di Docker Desktop (tanpa detail health, exit code `init`, probe, atau `check_worker`), dan verifikasi A3 pada laptop ini 2026-11-30 (78 test Django OK, health 200/200, `check_worker` `model_missing` exit 1). A5 tidak mencatat command, versi Docker, hostname, atau log; persetujuan GitHub A5 dilaporkan pengguna tetapi tidak diperiksa dari repo. Butir DoD G0 nomor 1 dicatat terpenuhi atas dasar laporan ini; lengkapi log A5 di `docs/contributions.md` bila tersedia. Butir 6 (AC0.1) tetap terbuka: repo masih public (API GitHub 2026-11-30), undangan gunggek belum terkonfirmasi, dan kalender/template/NIM belum dikonfirmasi.

**Status review PR #3:** temuan kontras ditangani pada `bc06728` dan verifikasi lokal saat ini 6.87:1/5.74:1; render Django serta 11 test UI/worker terbaru lulus. Temuan digest ditangani dalam perubahan lokal pada Dockerfile/Compose, tetapi perlu review A5/A3 pada PR berikutnya. Approval A5 F1/F2 yang tercatat pada `15b10bc` berstatus `DISMISSED`; jangan menganggapnya sebagai approval aktif. Review tidak menggantikan uji lintas laptop atau uji keyboard manual.

### Langkah penutupan G0: status pekerjaan tersisa

Kerjakan jalur repository/PR terlebih dahulu agar hasil lain dapat masuk melalui proses yang sah. Dataset dan uji Docker dapat berjalan paralel setelah pemilik serta aksesnya siap. Jangan mengubah status Sprint aktif sebelum keenam butir DoD G0 di atas terbukti.

1. **AC0.1 — repository dan koordinasi (A1; admin repository membantu bila bukan A1).**
   - Ref remote `main` dan default `origin/HEAD` sudah ada; PR #3 telah merge. Jangan membuat `main` kedua atau mengulang integrasi yang sama.
   - Proteksi `main` tercatat aktif pada checklist 28 November, tetapi status konfigurasi terkini belum diverifikasi. Penerimaan undangan/akses semua anggota dan kalender/template akademik masih terbuka; periksa bukti, jangan menganggap keberadaan ref sebagai bukti proteksi.
   - `docs/github-issues.md` mencatat 24 issue; verifikasi ulang status online, owner/reviewer dan akses anggota sebelum menutup AC0.1.
   - Lengkapi `docs/submission-checklist.md`: tanggal kuliah/tenggat, template IEEE dan peer-review resmi, NIM pengumpul, status izin/lisensi dataset, serta pemilik akun/akses. Jangan isi dengan asumsi; catat blocker bila belum dikonfirmasi.
   - Bukti selesai: ref/default/protection `main`, issue dan undangan dapat dilihat di GitHub, PR uji dengan CI hijau, serta checklist kalender/akademik berisi sumber konfirmasi.

2. **Review dan integrasi kode (pemilik task + reviewer di bagian 7).**
   - PR #1 F2 dan PR #2 F3 masih open, keduanya menarget `feature/M1.1-dataset-validation`; perubahan dasarnya telah masuk melalui PR #3. Jangan merge ulang. Setelah owner memastikan tidak ada perubahan unik, tutup sebagai superseded atau perbarui target melalui proses PR.
   - PR #3 merge commit `0c5f79b` dan dua check `test` sukses. Namun, approval A5 F1/F2 pada commit lama berstatus `DISMISSED`; pemilik perlu memastikan review formal terkini untuk pekerjaan lanjutan.
   - Render Django sudah diuji; label DEMO dan kontras token sudah diperbaiki. Uji keyboard manual, skip-link/focus serta navigasi 360/1366 px tetap perlu dicatat. `config.urls` baru memuat health endpoint, jadi jangan mengklaim browser route HOTELINS teruji.
   - Perubahan digest baru lokal; buat PR yang sesuai setelah basis/ruang lingkup branch ditetapkan, minta review A5 sebagai pemilik Docker serta A3 sebagai reviewer.

3. **M1.1 — data dan manifest final (A1; reviewer A2).**
   - M1.1 sudah diverifikasi dengan tiga sumber lokal; output 2.478/100/400, satu overlap gold dan satu duplikat train dikecualikan, hash raw tidak berubah. Manifest v1 terintegrasi melalui PR #28/#3 dan A2 menyetujui pada head PR #3. File raw tidak masuk Git.
   - Jangan ubah `training_ready=false` atau jalankan training; M1.1 selesai tidak berarti dataset siap training tanpa izin/approval yang disyaratkan tahap berikutnya.

4. **D1.1/I1.1 — runtime Docker di dua laptop (A5; reviewer A3 untuk D1.1, A2 untuk I1.1).**
   - Laptop ini: Docker engine aktif; Compose config dan clean build `--no-cache` berhasil memakai digest pin. Django check, migration check, 16 test Django, 21 test ML, Ruff, readiness/live 200, dan production-image system check lulus. Worker hidup dan melaporkan `model_missing` tanpa bundle. Persistensi volume diuji aman pada proyek terisolasi dan `system_identifier` tetap sama. Perubahan image belum dipasang ulang pada stack interaktif pada 2026-11-29; laptop kedua kemudian dilaporkan berhasil (lihat pembaruan 2026-11-30).
   - Pada laptop kedua, hidupkan Docker Desktop Linux engine; pastikan `docker info` berhasil. Jika `.env` belum ada, salin `.env.example` sekali; jangan menimpa `.env` yang sudah ada dan jangan membagikan nilainya.
   - Jalankan:
     ```powershell
     docker compose -f compose.yaml -f compose.dev.yaml config --quiet
     docker compose -f compose.yaml -f compose.dev.yaml up --build -d
     docker compose -f compose.yaml -f compose.dev.yaml ps
     docker compose -f compose.yaml -f compose.dev.yaml logs --tail=100 db init web worker
     docker compose -f compose.yaml -f compose.dev.yaml exec db pg_isready -U hotelins -d hotelins
     docker compose -f compose.yaml -f compose.dev.yaml exec web python manage.py check
     docker compose -f compose.yaml -f compose.dev.yaml exec web python manage.py makemigrations --check --dry-run
     docker compose -f compose.yaml -f compose.dev.yaml exec web python manage.py test apps tests
     docker compose -f compose.yaml -f compose.dev.yaml exec web python -m unittest discover -s ml/tests -p "test_*.py"
     docker compose -f compose.yaml -f compose.dev.yaml exec web python -m ruff check .
     docker compose -f compose.yaml -f compose.dev.yaml exec web python -m ruff format --check .
     ```
   - Pastikan `init` exit 0 dan DB healthy. Jalankan probe berikut dan pastikan keduanya mencetak `200`:
     ```powershell
     (Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/health/live/).StatusCode
     (Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/health/ready/).StatusCode
     ```
     Worker harus tetap hidup/backoff dengan `model_missing`, serta tidak meng-claim job tanpa model. Tanpa model bundle, `check_worker` boleh exit 1 dengan kode tersebut; itu bukan bukti bundle nyata termuat.
   - Untuk persistensi tanpa menghapus data: catat `system_identifier` dengan `docker compose -f compose.yaml -f compose.dev.yaml exec -T db psql -U hotelins -d hotelins -Atc "SELECT system_identifier FROM pg_control_system();"`, jalankan `docker compose -f compose.yaml -f compose.dev.yaml down` (jangan tambah `-v`), naikkan ulang, lalu pastikan identifier sama. Sesuaikan user/database dari `.env` bila berbeda.
   - Ulangi semua probe pada laptop kedua. Catat hostname/perangkat, versi Docker, command + exit code, health/log relevan dan bukti volume pada `docs/contributions.md`/bukti D1; jangan mencatat kredensial. Minta review A3/A2, kemudian gabungkan lewat PR.

**Penutupan G0, 2026-11-30 (atas konfirmasi pengguna/A3):** keenam butir DoD dicatat terpenuhi dengan keterbatasan berikut. (1) Dua laptop: dilaporkan berhasil, tanpa log A5 (lihat pembaruan laptop kedua). (2)–(5) tidak berubah: CI PR #3 hijau, 24 test ML dan 78 test Django lulus, manifest v1 disetujui A2, bukti UI 360/1366 px. (6) Repository: `main` terproteksi (dilaporkan pengguna; konfigurasi tidak diperiksa ulang dari sini); akses A4 dilaporkan sudah aktif dengan username GitHub `suandewi24126-tech` (bukan `gunggek` yang tercatat sebelumnya; belum diverifikasi lewat API); keputusan pengguna: **repository tetap public**, menyimpang dari rencana awal "privat", sehingga raw/processed dataset, secret, dan artefak model tidak boleh masuk Git; 24 issue tercatat pada `docs/github-issues.md`; `docs/contributions.md` tersedia; GPU M2.1 tercatat pada `reports/experiments/compute-plan.md`. Kalender: presentasi/demo proyek jatuh tempo 1 Desember 2026 pagi (jam belum dirinci; sumber pengguna 2026-11-30), sehingga seluruh bahan presentasi harus siap pada saat itu. Template: contoh artikel IEEE conference A4 dosen tersedia di `docs/rtm/Artikel Ilmiah_Sains Data.pdf`; format peer-review baru dikirim dosen setelah demo proyek akhir (RTM), jadi belum tersedia. **Blocker tercatat:** (a) NIM pengumpul sudah ditetapkan pengguna: ketua, I Gusti Ngurah Agung Putra Hartayasa (A2), NIM 2408561079 menurut sampul `docs/rtm/2408561_Kelompok 3_...pdf`; berkas pengumpulan memakai pola RTM `NIM_Kelompok_Judul Tugas` (bukan blocker lagi); (b) jam presentasi dan bentuk bahan yang dinilai belum dirinci; (c) presentasi 1 Desember jauh lebih pendek daripada roadmap ±19 hari kerja, sehingga Sprint 2–4 tidak dapat selesai sebelum presentasi dan bahan presentasi hanya boleh memuat hasil yang benar-benar ada, sehingga sesuai §2 butir 5 tim perlu memutuskan penjadwalan ulang secara tertulis dan tidak memotong FR/NFR diam-diam. Checkbox tugas (AC0.1, F1, F2, F3, D1.1, M2.1) tetap menunggu approval/merge masing-masing dan tidak dicentang oleh penutupan ini.

**Penutupan akhir (prosedur semula):** setelah seluruh bukti tersedia, A1 mengisi checklist G0 dan pemilik/reviewer mengonfirmasi tidak ada blocker. Hanya setelah DoD G0 lengkap, perbarui status Sprint aktif ke Sprint 1 dan beri anggota lampu hijau. CI push `sprint-0` yang sudah hijau tidak menggantikan CI PR, review, manifest final, atau uji dua laptop.

### Sprint 1: Core Implementation (hari 3–6)

Tujuan: modul inti tiap anggota berfungsi dan dapat diuji tanpa menunggu seluruh fitur.

- [ ] **M1.2** A1 Guna, rev A2, 0,5 HO. `reports/data-quality.md`: statistik per split, distribusi label per aspek × empat kelas termasuk support netral/zero, missing value, duplikat, kandidat near-duplicate untuk review manual, catatan lisensi/atribusi. Bukti parsial 2026-11-29: laporan dibuat dari tiga split resmi saja; mencantumkan distribusi empat kelas per aspek, missing values, exclusions, pemeriksaan kandidat punctuation-only (0 kandidat), dan batas lisensi. `--verify-manifest` exit 0 dan 18 tes ML lulus (exit 0). Near-duplicate semantik belum ditinjau manual, review A2 belum dilakukan, dan Sprint 0/G0 masih terbuka; task belum selesai.
- [ ] **Q1.1** A1 Guna, rev A4, 1,25 HO. `docs/rtm-matrix.md` dan `reports/testing/test-plan.md`: FR-01–13 dan NFR-01–08 ke route/modul, test case T-01–19 positif/negatif, skenario UAT-01–10, nilai hitung manual untuk fixture analitik I2.1. Terima bila setiap FR/NFR memiliki test case dan pemilik modul menyetujui. Bukti parsial 2026-11-29: draf matriks dan test plan memakai definisi kebutuhan §3.4.1–3.4.2 serta skenario §3.9 dari PDF sumber di `docs/rtm/`; route ditandai target karena `config/urls.py` baru memuat health. Tercakup 13 FR, 8 NFR, 19 test fungsional, 8 uji NFR, 10 skenario UAT, dan oracle analitik I2.1. Dicatat ketidaksesuaian label NFR-06–08 pada tabel uji sumber. Review A4 2026-11-30: **approve dengan catatan** (`docs/a4-q1.1-review.md`). Belum ada UAT produk; persetujuan pemilik modul lain dan closing A1 masih terbuka; Q1.1 belum dicentang.
- [ ] **M3.2** A1 Guna, rev A2, 0,5 HO. `ml/tests/test_metrics.py` dengan nilai hitung manual independen: empat label eksplisit, label kosong, zero support. Bukti parsial 2026-11-29: tiga oracle independen tetap memeriksa metrik empat kelas, `labels=[]` sebagai TIDAK_DISEBUT, dan zero-support; tiga tes tambahan memanggil `evaluate_predictions` untuk tujuh aspek dan menguji checksum validation. Suite ML lulus 24 test, Ruff check/format dan `git diff --check` lulus. Review A2 masih diperlukan; tidak ada klaim kualitas model.
- [ ] **AC0.2** Pemilik A1 Guna, reviewer A4; koordinasi 0,25 HO, kontribusi setiap anggota 0,5 HO. `docs/literature-matrix.md`: minimal 10 artikel kredibel dengan DOI/link, metode, dataset, hasil, gap; setiap anggota membaca dan memverifikasi minimal dua artikel. Bukti parsial 2026-11-29: dibuat draf dengan 10 kandidat jurnal ABSA hotel/pariwisata Indonesia dan sumber pelengkap; DOI/judul yang kosong atau keliru pada CSV dikoreksi melalui rekaman/abstrak penerbit. Dua kandidat klasifikasi tingkat ulasan dikeluarkan dari hitungan inti. Verifikasi A4 dua artikel (Apriliani 2025; Yulianti & Nissa 2024) terisi di `docs/a4-ac0.2-verification.md` dari PDF open-access; A4 wajib mampu menjelaskan. Full-text anggota lain, validasi rubrik dosen, izin dataset, dan closing A1 masih terbuka; AC0.2 belum selesai.
- [ ] **M1.3** A2 Agung, rev A1, 2,0 HO. `ml/preprocessing.py` (jalur utama + ablation stopword/stemming), `ml/train_baseline.py`, `ml/configs/baseline.json`, grid pada validation, log. Terima bila vectorizer fit train saja, run ulang seed 42 reproducible, convergence warning ditangani, tidak ada evaluasi test. Progres A2 2026-11-29: commit `ae55132`, 24 konfigurasi, mean macro-F1 validation terbaik 0,541716. Rincian di `reports/experiments/baseline-sprint1.md`; menunggu review A1.
- [ ] **M3.1** A2 Agung, rev A1, 0,75 HO. `ml/evaluate.py` split validation: tujuh macro-F1 empat kelas, mean, support, confusion matrix; lulus `test_metrics.py`. Progres lokal 2026-11-29: `ml/evaluate.py`, 100 record validation terverifikasi, fixture memberi macro-F1 Kebersihan 2/3 dan mean 13/42. Menunggu tes independen M3.2 dan review A1.
- [ ] **M2.2** A2 Agung, rev A1, 0,75 HO. `ml/train_indobert.py`, `ml/configs/indobert.json`, `requirements/train.in`, smoke run subset train, revision hash dipin, truncation rate per split. Progres A2 2026-11-29: commit `706e1d6`, smoke CPU 16 teks train / 1 optimizer step, exit 0. Bukti di `reports/experiments/indobert-smoke.md`; menunggu review A1.
- [ ] **B1.1** A3 Udhena, rev A5, 2,5 HO. Login/logout; Review, SubmissionReceipt; schema AnalysisJob/AnalysisResult/AspectSentiment + migrations; `enqueue_review`; service create/update/delete dengan version; `POST/GET /api/v1/reviews/`. Urutan PR: schema Review, schema analysis + enqueue, service write, API. Progres parsial 2026-11-29 pada branch `feature/B1.1-staff-login-template`: template login dibuat dengan izin A4; `StaffAuthenticationForm` membatasi login ke akun staff, sesuai definisi admin. Tes mencakup alur login staf ke route dashboard bernama, serta akses dashboard anonim/non-staf. Commit A4 `6193686` menghubungkan namespace `analytics:dashboard_home`; A3 mengatur `LOGIN_REDIRECT_URL` ke nama route tersebut. Suite Django lulus 56/56; migration check, Django check, Ruff check/format, dan `git diff --check` lulus. Setelah migrasi dev yang sebelumnya tertunda diterapkan, smoke test langsung menghasilkan login GET HTTP 200, dashboard anonim HTTP 302 ke login, dan public reviews GET HTTP 200. A4 memperbaiki komentar multiline di commit `9a5b48c`; verifikasi browser halaman login tidak lagi menampilkan sintaks template mentah. Tidak ada horizontal overflow pada emulasi 360 px dan lebar 1365/1367 px, tetapi emulator tidak menghasilkan tepat 1366 px dan pemeriksaan ini hanya mencakup halaman login. Belum selesai: review A5 dan merge B1.1 ke `main`. `ImportBatch` tetap schema minimal untuk FK Review; alur impor termasuk B3.
- [ ] **B2.1** A3 Udhena, rev A4, 0,5 HO. Model hotel/fasilitas/jenis kamar/galeri + migrations, allowlist asset key, `seed_hotel` idempotent. Progres 2026-11-29: empat model dan migration awal dibuat; seed idempotent membuat placeholder `DEMO HOTEL` dan tidak menimpa data yang ada. Tes `apps tests` lulus 26 test pada PostgreSQL; migration check, Django check, Ruff, dan `git diff --check` lulus. Migrasi dev yang tertunda kini sudah diterapkan dan `seed_hotel` berjalan berhasil; `docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py test apps.hotels.tests` lulus 10/10. Belum ada aset hotel terverifikasi di `static/images/`, jadi allowlist saat ini kosong dan seed tidak mengarang fasilitas/kamar/foto. Review A4 2026-11-29: **approve dengan catatan aset** (`docs/a4-b2.1-review.md`); allowlist kosong diterima. Provenance aset galeri masih diperlukan sebelum galeri diisi. B2.1 belum dicentang sampai DoD aset/koordinasi closing terpenuhi.
- [ ] **U1** A4 Gek, rev A3, 2,0 HO. Beranda, Tentang, Jenis Kamar, Ulasan, Berikan Ulasan; submit via fetch dengan Idempotency-Key; membaca DB setelah B1.1/B2.1 merged (fixture berlabel sebelum itu). Progres 2026-11-30: halaman publik + filter DB; `static/js/reviews.js` (CSRF + Idempotency-Key); UI align preview; nav seimbang; uji `tests.test_u1_u3_pages` + bukti 360/1366/keyboard `reports/testing/a4-ui-evidence.json` exit 0. **Siap review A3**; belum dicentang sampai approval A3. RoomType DB tetap kosong sampai B2.2 (UI katalog fallback).
- [ ] **U3.1** A4 Gek, rev A5, 0,5 HO. Template dashboard analitik dan `static/js/charts.js` memakai fixture JSON berlabel DEMO sesuai field RULES bagian 6. Progres 2026-11-30: `static/js/charts.js` + `HotelinsCharts.DEMO_SUMMARY` (field summary/aspects); Chart.js lokal; dashboard KPI + dua chart. **Siap review A5**; belum dicentang sampai approval A5.
- [ ] **I1.2** A5 Chokro, rev A3, 2,0 HO. `apps/analysis/jobs.py`: claim, lease, complete, fail, retry, penolakan hasil stale; worker loop; test `TransactionTestCase` dengan fake predictor khusus test. Progres 2026-11-30 (kode dari `feature/absa-worker`, sudah ada di `sprint-1`): `claim_next_job`, `complete_job`, `fail_job`, `retry_failed_job`, worker loop, dan `check_worker` tersedia. `tests.integration.test_worker_flow` memakai `TransactionTestCase` dengan `FixturePredictor` khusus test: 9 test (tujuh aspek unik, lease expiry, attempt final menjadi failed, jadwal retry kontrak, prediksi tidak valid tanpa retry, penolakan hasil stale setelah edit, requeue, concurrent claim melewati job terkunci, atomisitas completion) lulus di PostgreSQL 17 lewat `docker compose ... exec web python manage.py test tests.integration.test_worker_flow`, exit 0. Worker tanpa bundle melaporkan `model_missing` (`check_worker` exit 1) dan tidak meng-claim job. Belum selesai: review A3 dan merge ke `main`; belum dicentang.
- [ ] **I2.1** A5 Chokro, rev A3, 1,0 HO. `apps/analytics/services.py` sesuai rumus RULES bagian 7; lulus fixture hitung manual dari Q1.1. Progres 2026-11-30 (kode dari `feature/absa-worker`, sudah ada di `sprint-1`): `get_analytics_data()` membaca satu snapshot SELECT dan memakai hasil terkini dari model aktif; rating dihitung sekali per ulasan atas seluruh N, persentase sentimen memakai jumlah penyebutan, pending/processing/failed/stale dihitung terpisah dan tidak masuk C. `apps.analytics.tests` (5 test, termasuk oracle hitung manual Q1.1, penyebut nol menghasilkan `null`, hasil tidak lengkap dihitung stale) lulus di PostgreSQL 17, exit 0. Belum mencakup filter dasar/analisis dan tren (di luar I2.1). Belum selesai: review A3 dan merge ke `main`; belum dicentang.

**DoD Sprint 1 (gate G1):**

1. Submit publik melalui UI menyimpan Review + job pending secara atomik; replay idempotent; test login/logout, CSRF, dan validasi lulus pada PostgreSQL.
2. Worker lulus test concurrent claim, lease expiry, retry, dan stale completion dengan fake predictor yang hanya ada di test.
3. Service analitik lulus fixture hitung manual.
4. Grid baseline selesai pada validation dengan konfigurasi terpilih dan log; evaluator lulus `test_metrics.py`; smoke run IndoBERT berjalan atau blocker GPU tercatat dengan rencana.
5. Lima halaman publik membaca DB; test plan dan matriks RTM disetujui.

**Audit G1, 2026-11-30 (belum gate):** setelah `fix/pr36-ui-followups` digabung ke `sprint-1`, stack dev dinaikkan pada laptop ini (`db` healthy, `init` exit 0, `web`/`worker` hidup). `manage.py check` exit 0, `makemigrations --check --dry-run` "No changes detected", `manage.py test apps tests` 78 test OK pada PostgreSQL 17, `unittest ml/tests` 24 test OK, Ruff check/format lulus (106 file), `/health/live/` dan `/health/ready/` 200, lima halaman publik 200 dan `/dashboard/` anonim 302 ke login, `check_worker` di container `worker` melaporkan `model_missing` (exit 1). Status per butir: (1) tercakup oleh `tests.integration.test_review_flow` 30 test (atomik, replay idempotent, konflik payload, CSRF, login/logout, validasi); (2) `tests.integration.test_worker_flow` 9 test; (3) `apps.analytics.tests` 5 test dengan oracle Q1.1; (4) grid baseline, evaluator dan smoke IndoBERT berkas ada pada `sprint-1` (`reports/experiments/`), review A1 belum; (5) beranda, tentang, kamar, ulasan dan form membaca DB (`RoomType` kosong sampai B2.2, UI memakai fallback), test plan dan matriks RTM belum disetujui seluruh pemilik modul. Bukti tambahan 2026-11-30: smoke submit terhadap stack dev dengan `Client(enforce_csrf_checks=True)` dalam transaksi yang di-rollback (tanpa data tersisa): GET `/reviews/new/` 200; POST `/api/v1/reviews/` 201 menghasilkan 1 Review + 1 SubmissionReceipt + 1 AnalysisJob `pending`; replay Idempotency-Key sama 200 dengan review id sama; rating 9 menghasilkan 400; tanpa token CSRF 403. `python -m ml.data --raw-dir Datasets --out-dir data/processed --manifest data/manifests/v1.json --verify-manifest` exit 0 (2.478 train, satu duplikat train dan satu overlap gold dikecualikan, `training_ready=false`), hash tiga sumber mentah identik dengan manifest, dan tiga ekspor identik byte per byte dengan regenerasi. Catatan perintah: `--manifest` default adalah `v1.draft.json` dan verifikasi memerlukan `--out-dir`; tanpa keduanya perintah gagal. CI (`.github/workflows`) menjalankan check, migrate, `makemigrations --check`, `manage.py test apps tests`, test ML, dan Ruff pada PostgreSQL 17. Butir 1–4 dan bagian pertama butir 5 (halaman membaca DB) terbukti oleh kode dan test. Yang belum terbukti: persetujuan test plan dan matriks RTM oleh pemilik modul (baru review A4 pada Q1.1 tercatat), serta review reviewer per task. Hasil ini bukti kode dan test, bukan gate: review pemilik/reviewer dan merge ke `main` masih diperlukan per task, dan G0 tetap harus tertutup terlebih dahulu.

### Sprint 2: Integration & Feature Completion (hari 7–10)

Tujuan: semua komponen terhubung. Target alur: tamu mengirim ulasan, data tersimpan, worker memproses dengan model ABSA nyata, tujuh aspek tersimpan, dashboard menampilkan hasil.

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

**DoD Sprint 2 (gate G2):**

1. Alur end-to-end berjalan di Docker dengan bundle baseline nyata, bukan mock: submit, DB, worker, tujuh aspek, dashboard.
2. Edit, retry, dan hapus memperbarui agregasi; model version terlihat admin.
3. 14 halaman terhubung tanpa fixture aktif.
4. Perbandingan validation kedua model selesai, atau blocker IndoBERT terdokumentasi dengan keputusan tim.
5. Bug blocking tercatat dengan pemilik perbaikan.

### Sprint 3: Evaluation & Deployment (hari 11–14)

Tujuan: model dan aplikasi diuji, sistem berjalan di lingkungan deployment. Urutan wajib: M4.1, lalu M4.2 (freeze), baru M5.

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

A2–A5 menyisakan sekitar 1 HO pada Sprint 3 untuk memperbaiki bug modulnya. A1 memakai cadangan setara untuk triase/retest dan memperbaiki hanya alat QA miliknya.

**DoD Sprint 3 (gate G3):**

1. Model dibekukan berdasarkan validation dan benchmark sebelum test dibuka; metrik test kedua model valid dan dapat ditelusuri ke hash/config.
2. Hasil FR, UAT, dan usability terdokumentasi; bug blocking ditutup dan diuji ulang.
3. Deployment HTTPS terverifikasi dari luar host; backup/restore teruji; NFR terukur dan dilaporkan jujur.

### Sprint 4: Paper & Final Delivery (hari 15–17, buffer 2 hari)

Tujuan: artikel, dokumentasi, dan paket pengumpulan lengkap. Bahan dikumpulkan sejak Sprint 0 melalui AC1.1, bukan dimulai dari nol.

- [ ] **AC1.1** Pemilik A1, reviewer A3; kontribusi semua anggota, berjalan sejak Sprint 0. `docs/contributions.md` per PR: tanggal, ID, output, pengujian, reviewer; literatur dan eksperimen tercatat saat dikerjakan. Bukti: belum ada.
- [ ] **AC1.2** Pemilik A1, reviewer A4; penulis semua anggota sesuai tabel, sekitar 1,5 HO per anggota. Bagian artikel sesuai tabel di bawah, ditulis sendiri oleh anggota. Bukti: belum ada.
- [ ] **AC1.3** A1 Guna, review semua, 0,5 HO (koordinasi). Peer-review internal, evaluasi diri tim (IK2b), format template IEEE A4, PUEBI, verifikasi referensi, pemeriksaan similarity/AI melalui jalur resmi. Bukti: belum ada.
- [ ] **R1.1** A3 Udhena, rev A2, 0,5 HO. README final dan uji jalan dari clean checkout termasuk pengambilan bundle. Bukti: belum ada.
- [ ] **R1.2** A1 Guna, rev A4, 0,5 HO (koordinasi). ZIP `NIM_Kelompok_Judul Tugas`, checklist pengumpulan, artikel DOCX/PDF, bukti kontribusi. Bukti: belum ada.
- [ ] **R1.3** Pemilik A1, reviewer A5; peserta semua anggota. Rehearsal demo; setiap anggota menjelaskan modul dan kontribusinya; regresi pada perbaikan terakhir. Probe uptime 7 hari (A5) selesai dan dilaporkan. Bukti: belum ada.

| Bagian artikel | Penulis |
|---|---|
| Introduction, sintesis Literature Review dari matriks AC0.2 | A1 Guna (setiap anggota menyumbang ringkasan dua artikel yang dibacanya) |
| Methodology: dataset, kualitas data; Results: evaluasi perangkat lunak (FR/UAT/NFR) | A1 Guna |
| Methodology: preprocessing, TF-IDF + LR, IndoBERT, skenario eksperimen, metrik; Results: hasil dan error analysis model | A2 Agung |
| Methodology: arsitektur sistem, backend, database | A3 Udhena |
| Methodology: mockup/UI dan alur pengguna; Results: usability; Conclusion and Further Works (dari temuan semua bagian) | A4 Gek |
| Methodology: integrasi ML, worker, analitik, deployment; Results: benchmark resource dan operasional | A5 Chokro |
| References | Dikelola A1 di reference manager; setiap penulis bertanggung jawab atas rujukan di bagiannya |

**DoD Sprint 4 (gate G4):** artikel IEEE final DOCX/PDF dengan enam bagian, aplikasi berjalan dari clean checkout, hasil evaluasi, dokumentasi, bukti kontribusi, dan ZIP lengkap serta diverifikasi semua anggota.

### Matriks anggota × sprint

| Anggota | Sprint 0 | Sprint 1 | Sprint 2 | Sprint 3 | Sprint 4 | Total teknis |
|---|---|---|---|---|---|---|
| A1 Guna | M1.1 (1,0); AC0.1 koord (0,5) | M1.2, Q1.1, M3.2 (2,25); AC0.2 koord | I3.3, Q1.2 (1,5) | Q1.3, Q2.1, D2.4 (1,75) | AC1.3, R1.2 koord; tulis artikel | 6,5 HO + 3,0 koordinasi |
| A2 Agung | F2, M2.1 (1,25) | M1.3, M3.1, M2.2 (3,5) | M1.4, M2.3, M3.3 (2,25) | M4.2, M5 (2,0) | Tulis artikel | 9,0 HO + waktu tunggu GPU |
| A3 Udhena | F1 (1,5) | B1.1, B2.1 (3,0) | B1.2, B3, I3.1 (3,5) | Q1.4, D2.2 (1,25) | R1.1 (0,5); tulis artikel | 9,75 HO |
| A4 Gek | F3 (1,5) | U1, U3.1 (2,5) | U2, U3.2, B2.2 (3,5) | Q2.2 (1,5) | Tulis artikel | 9,0 HO |
| A5 Chokro | D1.1, I1.1 (1,5) | I1.2, I2.1 (3,0) | I1.3, I2.2, D1.2, I3.2 (3,25) | M4.1, D2.1, D2.3 (2,25) | Uptime; tulis artikel | 10,0 HO |

Semua anggota juga mengerjakan AC0.2 (0,5 HO), AC1.2 (sekitar 1,5 HO), review PR (0,5–1 HO), dan cadangan Sprint 3 (sekitar 1 HO; A1 triase/retest, A2–A5 perbaikan modul).

## 7. Katalog 24 tugas asli

`DoD umum`: memenuhi kontrak RULES, pengujian relevan lulus, tidak ada secret/data mentah baru di commit, reviewer menyetujui, dan bukti dicatat pada checklist bagian 6. Tugas induk selesai hanya bila seluruh subtugasnya selesai. Kesulitan: R rendah, S sedang, T tinggi.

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
- **Q2.** File: `reports/testing/uat.md` (A1), `reports/testing/usability.md` dan `docs/ui-map.md` (A4). Output: UAT-01–10, uji mobile/keyboard, catatan responden dan temuan. DoD: minimal satu pengguna per peran sasaran (asumsi proyek), persetujuan dan keterbatasan representativitas dicatat; masalah blocking diperbaiki dan diuji ulang; tidak mengarang jawaban.
- **D2.** File: `docs/deployment.md`, konfigurasi produksi, `reports/testing/benchmarks/` (A5), `docs/backup-restore.md` (A3), `reports/testing/nonfunctional.md` (A1). Output: URL HTTPS, bukti NFR-01–08, benchmark 1.000 ulasan, backup/restore dan uptime. DoD: DEBUG off, DB tidak publik, worker survive restart, restore diuji, missing model gagal jelas, hasil NFR-03 dilaporkan jujur; gagal target harus diselesaikan atau memperoleh revisi resmi.
- **AC0.** File: `docs/literature-matrix.md`, `docs/submission-checklist.md`, `docs/contributions.md`, `.github/pull_request_template.md`. Output: repository dan papan kerja, template resmi, deadline kalender, minimal 10 artikel kredibel dengan DOI/link serta gap, koreksi lima referensi lama. DoD: setiap anggota membaca minimal dua artikel dan memeriksa metadata/klaim; izin penggunaan dataset dicatat; template sesuai dosen.
- **AC1.** File: `Tugas Kelompok 2/`, `docs/contributions.md`, `reports/`. Output: artikel IEEE A4 DOCX/PDF berbahasa Indonesia sesuai PUEBI, peer-review anggota, evaluasi diri tim, catatan presentasi. DoD: enam bagian RTM lengkap, hasil dapat ditelusuri ke eksperimen, format/similarity/aturan AI dipenuhi sesuai pemeriksaan resmi, semua anggota dapat menjelaskan pekerjaannya.
- **R1.** File: README final, release manifest, arsip final. Output: tag rilis, paket `NIM_Kelompok_Judul Tugas.zip` (NIM pengumpul dikonfirmasi pada AC0.1), instruksi run/model, artikel dan bukti kontribusi. DoD: orang lain berhasil menjalankan dari clean checkout; secret tidak ikut; model/data distribusi mengikuti izin; seluruh anggota memverifikasi demo.

## 8. Beban kerja, dependensi, dan pemetaan RTM

### Evaluasi keseimbangan beban

| Anggota | Teknis | Koordinasi | Tugas induk | Review PR (perkiraan) | Kompleksitas dan risiko |
|---|---|---|---|---|---|
| A1 Guna | 6,5 HO | 3,0 HO | 6 (I3, Q1, Q2, AC0, AC1, R1) | 8 | Rendah–sedang; bergantung pada build integrasi tepat waktu |
| A2 Agung | 9,0 HO | - | 6 (F2, M1–M5) | 8 | Tinggi; GPU, waktu training, freeze sebelum test |
| A3 Udhena | 9,75 HO | - | 4 (F1, B1, B2, B3) | 10 | Tinggi; transaksi, migrations, impor |
| A4 Gek | 9,0 HO | - | 4 (F3, U1, U2, U3) | 8 | Sedang; 14 halaman, banyak state UI |
| A5 Chokro | 10,0 HO | - | 4 (D1, D2, I1, I2) | 9 | Tinggi; konkurensi worker, deployment, NFR |

Jumlah tugas induk tidak mencerminkan beban: enam tugas A1 sebagian besar berupa QA dan koordinasi, sedangkan empat tugas A5 memuat konkurensi dan operasi. Beban teknis A2–A5 berada pada rentang 9,0–10,0 HO (selisih sekitar 10%). A1 memiliki 6,5 HO teknis nyata (`ml/data.py` + tests, fixture metrik, test plan, eksekusi integrasi/black-box/UAT) ditambah 3,0 HO koordinasi (1,5 HO task terjadwal dan 1,5 HO cadangan monitoring), sesuai peran QA dan koordinator.

Pengalihan yang dilakukan untuk menyeimbangkan beban:

- Dari A2: validasi dataset/manifest (ke A1, termasuk data quality, bukan core ML), fixture uji metrik independen (A1), benchmark resource CPU (A5), integrasi bundle ke worker (A5). A2 tidak memegang UI, schema DB, atau Docker.
- Dari A5: UI analitik dan layar admin (A4), schema penyimpanan hasil dan `enqueue_review` (A3), backup/restore (A3), penyusunan laporan NFR (A1). Docker dipecah: fondasi di Sprint 0, finalisasi di Sprint 2, deployment di Sprint 3.
- Dari A3: form/view/template hotel (A4), verifikasi integrasi manual dan laporan (A1).

Ketimpangan yang tersisa dan mitigasinya:

1. A5 tertinggi (10,0 HO) dengan risiko operasional. Mitigasi: A3 membantu D1.2 bagian Django/DB melalui review; A2 memverifikasi bundle di container. Jika pada pertengahan Sprint 2 D1.2 tertinggal, bagian quickstart README dan skrip init dipindah ke A3 melalui PR dokumentasi.
2. A2 memiliki risiko waktu tunggu GPU di luar HO. Mitigasi: M2.1 memeriksa GPU di Sprint 0; training berjalan paralel dengan pekerjaan lain; jika M3.3 tertinggal, A1 boleh menyusun tabel dan visual laporan dari output evaluator yang sudah ada (bukan training, tuning, atau memilih model).
3. A3 memegang jumlah review tertinggi. Mitigasi: reviewer kedua dari A4/A1 untuk PR UI dan test; review PR kecil diprioritaskan sesuai urutan dependensi.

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
| Evaluasi perangkat lunak (IK7c) | Q1 T-01–19, Q2 UAT-01–10 dan usability, D2 NFR-01–08 |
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
| Konflik migration/layout | A3/A4 | Satu pemilik per file, PR kecil, review lintas pemilik |
| Integrasi terlambat sehingga QA menumpuk | A1 | Gate G1/G2 dipantau harian; test case disiapkan di Sprint 1 |
| Deadline/template/hosting belum pasti | A1 (kalender/template), A5 (hosting) | Dicatat pada AC0.1/D2; gunakan roadmap relatif |
| Artikel tidak memenuhi RTM | Semua, koordinasi A1 | Minimal 10 sumber terverifikasi, penulisan anggota, bukti evaluasi nyata |

### Pekerjaan pertama masing-masing anggota

- **A1 Guna:** AC0.1 (repository privat, proteksi, 24 issue, kalender, permintaan template IEEE), lalu M1.1 validasi dataset dan manifest.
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
