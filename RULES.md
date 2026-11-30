# Standar kolaborasi dan kontrak HOTELINS

Versi kontrak data/API: `1.0`. Alur kerja diperbarui 30 November 2026; kontrak data/API tidak berubah. Dokumen ini normatif untuk implementasi yang direncanakan; keberadaan aturan tidak berarti kode sudah tersedia. Arsitektur, peran anggota, sprint, tugas, dan status ada di `PLANNING.md`; kepemilikan file ada di bagian 3 dokumen ini; prosedur agent ada di `AGENTS.md`.

## 1. Scope dan perubahan keputusan

Bangun aplikasi satu hotel, ulasan bahasa Indonesia, tujuh aspek/empat kelas, seluruh FR-01–13, dan evaluasi/deployment sesuai RTM. Jangan menambah booking, pembayaran, multi-tenant, chatbot, atau servis baru tanpa keputusan scope dari tim. Refactor hanya bila diperlukan untuk pekerjaan aktif.

Perubahan enum, payload, formula, schema bersama, atau dependensi lintas modul wajib memperbarui dokumen ini dan pengujian kontrak dalam PR yang sama, dengan review pemilik modul terdampak. Perubahan kebutuhan akademik tidak otomatis sah karena dokumen kode diubah: catat persetujuan dosen untuk deviasi terhadap laporan/RTM. Perubahan API yang mematahkan kompatibilitas membutuhkan versi baru atau migrasi seluruh pemanggil dalam PR terkoordinasi.

## 2. Standar kode dan dependensi

- Python: PEP 8, indentasi 4 spasi, `snake_case` variabel/fungsi/modul, `PascalCase` kelas, `UPPER_SNAKE_CASE` konstanta. Ruff formatter dan linter menjadi pemeriksa utama. Type hint pada service publik, kontrak ML, dan struktur payload; hindari abstraksi generik tanpa pemakaian nyata.
- HTML: Django templates dengan escaping default, semantic HTML, label terhubung ke input, heading berurutan, tombol untuk aksi, link untuk navigasi. Jangan memakai `safe` pada teks ulasan. Indentasi 2 spasi.
- CSS: lowercase `kebab-case`, class bermakna seperti `.review-card`, variabel desain bersama di `tokens.css`; file per area, bukan style inline berulang. Indentasi 2 spasi.
- JavaScript: vanilla JS, `const`/`let`, `camelCase`, `async/await`, indentasi 2 spasi; DOM memakai `textContent` untuk data tamu. Jangan memasukkan ulasan mentah melalui `innerHTML`. Tangani error fetch dan disable tombol hanya selama request.
- Direktori/file baru lowercase; nama test `test_<behavior>.py`. Source lama berbahasa Indonesia tidak diubah namanya massal. UTF-8 dan LF untuk file baru; shell script harus LF.
- View tipis: validasi → service → response. ORM write dan transaksi di service; kalkulasi analitik di `apps/analytics/`; model training di `ml/`. Jangan memanggil model dari template atau view submit.
- Komentar menjelaskan alasan yang tidak jelas dari kode; hindari komentar yang mengulang satu baris kode. Docstring untuk kontrak dan perilaku edge case.
- Runtime Python 3.12 dan Django 5.2 LTS. Gunakan `pip-tools` untuk menghasilkan lock `requirements/base.txt`, `dev.txt`, `train.txt` dari `.in`; semua versi langsung/transitif dipin dengan hash. Dev/train memakai constraint base untuk paket yang sama. CI menguji resolusi lock pada Linux container; setiap eksperimen merekam environment training tersendiri bila platform GPU berbeda.
- `base` berisi Django, psycopg, Gunicorn, WhiteNoise, scikit-learn dan loader baseline; `dev` menambah Ruff/pip-tools; `train` menambah Torch/Transformers dan kebutuhan eksperimen. Pin subset inference Torch hanya jika model rilis beralih ke IndoBERT. Jangan memasukkan dependency training ke baseline image tanpa kebutuhan.
- Bootstrap 5.3 dan Chart.js 4 disimpan di `static/vendor/` dengan versi persis, checksum, lisensi, dan sumber. Tidak bergantung CDN pada demo. Tidak menambah React/Vue/DRF/Redis/Celery untuk scope ini.

## 3. Kepemilikan dan dependency modul

Tabel ini sumber tunggal kepemilikan file. Pemilik adalah satu-satunya yang mengubah path tersebut tanpa koordinasi; anggota lain mengusulkan perubahan melalui issue atau PR yang direview pemilik. Tests mengikuti pemilik file yang diuji kecuali disebut lain.

| Path | Pemilik | Batas tanggung jawab |
|---|---|---|
| `ml/data.py`, `ml/tests/test_data.py`, `ml/tests/test_metrics.py`, `data/manifests/`, `reports/data-quality.md` | A1 Guna | Validasi, deduplikasi, exclusions, manifest, uji metrik independen; tidak melatih/tuning model |
| `reports/testing/` (kecuali `benchmarks/` dan `usability.md`), `docs/rtm-matrix.md`, `docs/contributions.md`, `docs/literature-matrix.md`, `docs/submission-checklist.md`, `.github/pull_request_template.md` | A1 Guna | Test plan, hasil uji, bug tracking, koordinasi; tidak memperbaiki bug modul lain |
| `ml/schema.py`, `ml/preprocessing.py`, `ml/train_baseline.py`, `ml/train_indobert.py`, `ml/evaluate.py`, `ml/inference.py`, `ml/configs/`, `ml/tests/` lainnya, `requirements/train.*`, `reports/experiments/` (kecuali `resource-benchmark.md`), `artifacts/models/` | A2 Agung | Kontrak/training/evaluasi/bundle bebas Django; tidak mengelola HTTP/job/DB |
| `manage.py`, `config/`, `requirements/base.*`, `requirements/dev.*`, `.github/workflows/`, `.gitignore`, `.gitattributes`, `README.md` | A3 Udhena | Konfigurasi root, dependency, CI, health web |
| `apps/accounts/`; `apps/reviews/` kecuali `views.py`/`urls.py`; `apps/hotels/` kecuali `forms.py`/`views.py`/`urls.py`; `apps/analysis/models.py`, `apps/analysis/services.py`, `apps/analysis/migrations/`; `tests/integration/test_review_flow.py`; `docs/backup-restore.md` | A3 Udhena | Auth, schema dan service ulasan/hotel, schema penyimpanan hasil, `enqueue_review`, API ulasan, impor/ekspor/filter; tidak menghitung formula dashboard atau menjalankan protokol worker |
| `templates/`, `static/`, `views.py` dan `urls.py` halaman pada `apps/hotels/`, `apps/reviews/`, `apps/analytics/`; `apps/hotels/forms.py`; `docs/ui-map.md`; `reports/testing/usability.md` | A4 Gek | Render, interaksi, form UI; validasi bisnis tetap di service/form server milik A3; tidak mengubah label/polaritas di browser |
| `apps/analysis/` lainnya (`jobs.py`, `worker.py`, `management/`, tests worker); `apps/analytics/` kecuali `views.py`/`urls.py`; `tests/integration/test_worker_flow.py`; `Dockerfile`, `compose*.yaml`, `.dockerignore`, `.env.example`, `docker/`; `docs/deployment.md`; `reports/testing/benchmarks/`; `reports/experiments/resource-benchmark.md` | A5 Chokro | Orkestrasi job, status/retry, hasil, statistik, container, deployment; tidak melatih model saat aplikasi berjalan |

Fasilitas, room type dan profil dimiliki app hotels. `reviews` mengacu hotel; `analysis` mengacu review; `analytics` hanya membaca review dan hasil. Review service memakai satu entry point `analysis.services.enqueue_review()` di dalam transaksi yang sama; hindari signal tersembunyi. Retry manual memanggil fungsi di `apps/analysis/jobs.py`; schema analysis diubah A3 dengan review A5. Route halaman (`urls.py`, `views.py`) terpisah dari route JSON (`api_urls.py`, `api.py`). `ml/schema.py` tidak boleh mengimpor Django. Nama A1–A5, role, tugas, dan reviewer per tugas dipetakan pada PLANNING bagian 5–7.

## 4. Kontrak ABSA

### Label dan urutan kanonik

| Kode aspek | Nama dataset/UI | Posisi |
|---|---|---:|
| `LOKASI` | Lokasi | 0 |
| `KEBERSIHAN` | Kebersihan | 1 |
| `PELAYANAN` | Pelayanan | 2 |
| `KAMAR_FASILITAS` | Kamar & Fasilitas | 3 |
| `HARGA` | Harga | 4 |
| `MAKANAN_MINUMAN` | Makanan & Minuman | 5 |
| `FASILITAS_PENDUKUNG` | Fasilitas Pendukung | 6 |

Kelas kanonik berurutan: `POSITIF=0`, `NEGATIF=1`, `NETRAL=2`, `TIDAK_DISEBUT=3`. Enum dipakai bersama loader, trainer, evaluator, database validation, API dan UI. Jangan mengandalkan urutan alfabet output `classes_` sklearn; remap secara eksplisit. Dataset source menyimpan label tiga polaritas; aspek yang tidak tercantum diisi `TIDAK_DISEBUT`. `labels=[]` valid dan menjadi tujuh tidak-disebut, bukan tujuh netral.

Interface paket:

```python
load_predictor(model_dir: str) -> Predictor
Predictor.predict(texts: list[str]) -> list[Prediction]
```

Input sudah tervalidasi nonkosong, maksimal 5.000 karakter; predictor mengerjakan preprocessing sesuai manifest. Output satu record per input dalam urutan yang sama, selalu tujuh aspek unik:

```json
{
  "schema_version": "1.0",
  "model_version": "baseline-v1",
  "aspects": [
    {"aspect": "LOKASI", "polarity": "TIDAK_DISEBUT"},
    {"aspect": "KEBERSIHAN", "polarity": "POSITIF"},
    {"aspect": "PELAYANAN", "polarity": "NEGATIF"},
    {"aspect": "KAMAR_FASILITAS", "polarity": "POSITIF"},
    {"aspect": "HARGA", "polarity": "TIDAK_DISEBUT"},
    {"aspect": "MAKANAN_MINUMAN", "polarity": "TIDAK_DISEBUT"},
    {"aspect": "FASILITAS_PENDUKUNG", "polarity": "TIDAK_DISEBUT"}
  ]
}
```

Contoh di atas adalah fixture kontrak, bukan hasil model terlatih. Tidak ada confidence pada versi 1.0 karena belum ada kebutuhan kalibrasi. Worker menambahkan review ID, versi ulasan, dan waktu pemrosesan; model tidak perlu mengetahui database. Error loader/predictor berupa exception terstruktur, tidak mengembalikan label palsu. UI tidak mengubah label otomatis menjadi hasil koreksi manusia.

## 5. Skema database dan lifecycle hasil

Gunakan Django ORM/migrations dan PostgreSQL 17 untuk semua lingkungan. ID entitas aplikasi berupa UUID, kecuali Django User default; ID dataset tetap integer di sumber riset dan tidak menjadi primary key operasional.

| Entitas/app | Field utama dan constraint |
|---|---|
| Django User / accounts | Username unik, password hash bawaan Django, email opsional; `is_active` dan `is_staff` untuk akses operator |
| Hotel / hotels | Satu record, `singleton_key=1` unik dan CHECK=1; name, tagline, description, address, contact fields, star_level, established_year, total_rooms, updated_at |
| Facility / hotels | hotel FK, name, description, icon_key, active, sort_order |
| RoomType / hotels | hotel FK, name unik per hotel, description, capacity, area_m2, bed_info, floor_info, amenities JSON list, sort_order |
| HotelImage / hotels | hotel FK, room_type nullable FK, asset_key allowlist static, alt_text, sort_order |
| Review / reviews | hotel FK, guest_name nullable, rating CHECK 1..5, review_text, source_type, source_review_id nullable, imported_by nullable, import_batch nullable FK, reviewed_at nullable, created_at, updated_at, version integer, dedup_key nullable unique |
| SubmissionReceipt / reviews | idempotency_key UUID unik, payload_hash, review FK; replay sama kembali review yang sama, payload berbeda menghasilkan 409 |
| ImportBatch / reviews | uploader, filename, file_hash, state, total_rows, accepted, duplicate, invalid, error_summary; state preview/committed/rejected; commit_token unik |
| AnalysisJob / analysis | review OneToOne, status pending/processing/done/failed, target_review_version, target_model_version, attempts, available_at, locked_at, claim_token UUID nullable, error_code, updated_at |
| AnalysisResult / analysis | review OneToOne, review_version, model_version, schema_version, processed_at |
| AspectSentiment / analysis | result FK, aspect, polarity; UNIQUE(result, aspect), CHECK enum |

Tidak ada kolom `overall_sentiment`; `complaint_indication` dihitung dari hasil aspek terkini. ImportBatch error summary hanya nomor baris/kode error, tidak menyalin semua raw review ke log. Payload preview tersanitasi boleh disimpan sementara dalam JSONB batch, maksimum sesuai batas impor, dihapus setelah commit atau 24 jam; bukan penyimpanan dataset training.

Index awal: Review(hotel, reviewed_at), Review(rating), AnalysisJob(status, available_at), AspectSentiment(aspect, polarity). Jangan menambah index tanpa query nyata. Cascade delete review menghapus receipt, job, result dan aspek. Tamu tidak dapat menghapus; admin mendapat dialog konfirmasi. Tidak ada soft delete/histori prediksi penuh pada scope awal.

Satu hasil dianggap terkini hanya bila `result.review_version == review.version` dan `result.model_version == MODEL_VERSION` aktif. Hasil lama tidak boleh masuk statistik atau ditampilkan sebagai prediksi terbaru. Penggantian bundle dilakukan lewat rilis terkontrol dan command `reanalyze_reviews --all` untuk menjadwalkan semua review ke versi aktif; jangan membandingkan statistik campuran model tanpa penanda.

### Protokol worker

1. Buat Review, receipt bila ada, dan job pending dalam satu `transaction.atomic()`. Commit sebelum mengirim HTTP sukses; tidak ada inference atau pekerjaan thread di proses request.
2. Worker memuat bundle valid sekali. Bila tidak tersedia, tetap menunggu/backoff dan tidak claim job; `/health/ready` worker gagal dengan alasan model_missing.
3. Claim satu pending job yang waktunya tiba, atau processing job dengan lease kedaluwarsa, menggunakan `select_for_update(skip_locked=True)` dalam transaksi singkat. Isi claim_token baru, status processing, locked_at, dan tambah attempts. Simpan teks, target versi, dan token sebagai snapshot; commit sebelum inference.
4. Jalankan predictor di luar transaksi. Saat menyimpan, lock Review kemudian AnalysisJob dengan urutan konsisten; pastikan token dan kedua target versi masih cocok, review belum dihapus, dan model aktif belum berubah. Completion lama dibuang, tidak menimpa hasil job baru.
5. Dalam satu transaksi, ganti AnalysisResult dan tujuh AspectSentiment, kemudian status done. Kegagalan saat insert membatalkan seluruh tujuh hasil. Constraint plus validasi service memastikan tepat tujuh aspek, bukan hanya maksimum tujuh.
6. Exception sementara menjadwalkan retry setelah 30 lalu 60 detik, maksimal tiga attempts. Crash ditangani lease 300 detik; recovery attempt ketiga yang kedaluwarsa berakhir failed. Error permanen schema/manifest dicatat failed dan ditampilkan ke operator. Tidak melakukan busy loop.
7. Retry manual hanya admin untuk failed job; reset attempts dan token, jadwalkan target versi terkini, dan catat aksi. Endpoint retry tidak menggandakan job.
8. Setiap PATCH yang mengubah review (termasuk teks, rating atau nama) menaikkan `Review.version`, menghapus hasil lama dan mengganti job menjadi pending, target model aktif, attempts=0, token baru/null. Pilihan sederhana ini juga mencegah lost update metadata; PATCH no-op tidak menaikkan versi. Pemeriksaan expected version dan update berada dalam satu transaksi/row lock. Penghapusan review saat inference tidak boleh membuat worker crash terus-menerus.

Lease memakai clock database/UTC. Heartbeat proses ditulis lokal pada setiap siklus worker dan selesai inference; threshold healthcheck 300 detik agar tidak menganggap model sedang bekerja sebagai crash. Claim recovery dapat mengeksekusi ulang inference, tetapi token/version mencegah publikasi ganda; tidak mengklaim exactly-once execution. Model lambat yang melampaui lease harus terdeteksi dalam benchmark dan konfigurasinya diperbaiki.

## 6. Kontrak HTTP dan validasi input

UI dan endpoint JSON berada pada origin Django yang sama; tidak ada JWT/CORS lintas domain. Django session auth dan CSRF wajib untuk semua mutasi browser termasuk JSON. Admin berarti user active+staff; tamu tidak memiliki akun. Di deployment, gunakan rate limiting bawaan ingress untuk login dan submit publik, lalu uji melalui endpoint HTTPS pada D2. Tidak menambah cache/service untuk rate limiting pada scope aplikasi awal; keterbatasan perlindungan development lokal dicatat.

Route halaman: `/`, `/hotel/`, `/rooms/`, `/reviews/`, `/reviews/new/`, `/accounts/login/`, `/dashboard/`, `/dashboard/hotel/`, `/dashboard/reviews/`, `/dashboard/reviews/<uuid>/`, `/dashboard/sentiment/`, `/dashboard/aspects/`, `/dashboard/complaints/`, `/dashboard/imports/`. Logout hanya POST `/accounts/logout/`. Django admin `/admin/` hanya utilitas operator, tidak menggantikan UI HOTELINS.

| Endpoint | Akses | Perilaku |
|---|---|---|
| `POST /api/v1/reviews/` | Publik + CSRF | rating, text, guest_name opsional; Idempotency-Key wajib UUID; hotel ditentukan server |
| `GET /api/v1/reviews/` | Publik | Ulasan dan hasil publik; pagination/filter; tidak mengekspos job/error/importer |
| `GET /api/v1/admin/reviews/` | Admin | Daftar dengan status analisis dan metadata impor |
| `POST /api/v1/admin/reviews/` | Admin | Create manual, service dan validasi sama |
| `GET/PATCH/DELETE /api/v1/admin/reviews/<uuid>/` | Admin | Detail/ubah/hapus; PATCH harus memuat version untuk menolak konflik edit 409 |
| `POST /api/v1/admin/reviews/<uuid>/retry/` | Admin | Enqueue retry failed, respons 202 |
| `POST /api/v1/admin/imports/preview/` | Admin | Multipart upload, preview mapping, summary dan token; belum menulis Review |
| `POST /api/v1/admin/imports/<uuid>/commit/` | Admin pemilik batch | commit_token, mapping dan konfirmasi hotel; 201 batch committed, analisis tetap async |
| `GET /api/v1/admin/imports/<uuid>/` | Admin | Summary/progres job; error tidak memuat stack trace |
| `GET /api/v1/admin/reviews/export/?format=csv\|json` | Admin | Hasil sesuai filter, termasuk versi model/status dan tujuh kolom aspek |
| `GET /api/v1/admin/analytics/summary/` | Admin | Total, coverage, rating, polarity counts/percentages, complaint count/rate |
| `GET /api/v1/admin/analytics/aspects/` | Admin | Counts/rates/support per aspek |
| `GET /api/v1/admin/analytics/trends/` | Admin | Bulanan berdasarkan reviewed_at; unknown_date_count |
| `GET /api/v1/admin/analytics/by-rating/` | Admin | Distribusi rating dan polaritas aspek per rating |

Hotels/facility/room/gallery CRUD memakai Django forms + POST pada routes dashboard/hotel; tidak memerlukan REST endpoints tambahan. Keluhan memakai list reviews dengan `complaint=true`. Public summary berasal service analytics yang sama melalui server-rendered context.

Format sukses JSON: `{"data": {...}, "meta": {"schema_version": "1.0"}}`. List memakai data array dan meta `page`, `page_size`, `total`. Error: `{"error":{"code":"validation_error","message":"Masukan tidak valid","fields":{"rating":["Gunakan bilangan 1–5"]}}}`. API tanpa login 401, role salah 403, UUID hilang 404, konflik 409, file terlalu besar 413; input invalid 400. Halaman HTML boleh redirect ke login; API tidak mengirim HTML redirect. CSRF JSON error juga berupa 403 terstruktur.

Create review baru mengembalikan 201 dengan `id`, `version`, `analysis_status="pending"`, `created_at`. Replay key+payload sama mengembalikan 200 dengan ID sama; key berbeda tidak dideduplikasi global untuk tamu yang menulis teks sama. Kesalahan request tidak membuat job. Tanggal ISO 8601 dengan timezone, timestamp DB UTC, UI Asia/Makassar. Format field eksternal snake_case; UUID berupa string; enum uppercase.

Field respons yang harus dipakai fixtures/frontend (semua dibungkus `data`/`meta` seperti di atas):

| Respons | Field wajib |
|---|---|
| Public review item | `id`, `guest_name` (nama tampilan), `rating`, `text`, `reviewed_at` nullable, `created_at`, `analysis` nullable; analysis berisi `model_version`, `aspects` sesuai kontrak, `complaint` boolean |
| Admin review item/detail | Semua field public + `version`, `source_type`, `analysis_status`, `analysis_error_code` nullable; jangan mengirim stack trace |
| Preview/commit batch | `batch_id`, `state`, `total_rows`, `accepted`, `duplicate`, `invalid`, `errors` list `{row, code, message}`; preview menambah `commit_token`, `expires_at`; accepted preview berarti calon valid, belum tersimpan |
| Import progress | Field summary + `analysis_counts` (pending/processing/done/failed/stale) dari review yang diterima batch melalui Review.import_batch |
| Summary | `total_reviews`, `analyzed_reviews`, `analysis_counts`, `coverage_pct`, `average_rating`, `rating_counts` (key "1".."5"), `mention_count`, `polarity_counts`, `polarity_percentages`, `satisfaction_pct`, `complaint_reviews`, `complaint_rate_pct`, `urgent_reviews` |
| Aspects | List urutan kanonik: `aspect`, `positive`, `negative`, `neutral`, `not_mentioned`, `mentioned`, `positive_pct`, `negative_pct`, `neutral_pct`, `mention_rate_pct` |
| Trends | `months` list `{month: "YYYY-MM", analyzed_reviews, mention_count, polarity_counts, polarity_percentages}`, `unknown_date_count`; rentang default 6 bulan kalender terakhir termasuk bulan berjalan |
| By-rating | List rating 1..5: `rating`, `review_count`, `analyzed_reviews`, `mention_count`, `polarity_counts`, `polarity_percentages` |

`polarity_counts`/`polarity_percentages` memiliki key POSITIF, NEGATIF, NETRAL; TIDAK_DISEBUT dilaporkan terpisah pada aspek. `analysis_counts` saling eksklusif: done bila hasil terkini lengkap; selain itu status job pending/processing/failed jika target versi/model cocok; sisanya stale. Jumlahnya harus sama dengan total_reviews dalam summary. Batch menambahkan `deleted_reviews` agar accepted historis tetap dapat direkonsiliasi setelah penghapusan review; jumlah analysis_counts + deleted_reviews = accepted. `meta` analytics menambah `model_version`, `generated_at`, dan `filters` efektif; semua persen skala 0–100 atau null. Pada error API 5xx jangan mengirim data setengah lengkap sebagai sukses.

Validasi: rating integer 1..5 (boolean ditolak), text trim 10..5.000 karakter, guest_name trim maksimum 100 karakter opsional. Escape teks, jangan menghapus negasi/angka sebelum disimpan. Form tidak meminta tanggal palsu: ulasan web memakai waktu submit sebagai reviewed_at, impor boleh null. Data non-Indonesia/campuran tidak dipaksa lewat language detector yang belum dievaluasi; UI menjelaskan cakupan bahasa.

Filter bersama: `q`, `rating` (1..5), `aspect` (kode kanonik), `polarity`, `complaint=true|false`, `date_from`, `date_to`, `page`, `page_size` (default 20, maksimum 100). `q` mencari nama tampilan dan teks; urutan default created_at descending lalu id untuk stabilitas. Aspek+polaritas harus cocok pada pasangan yang sama, bukan dua aspek berbeda. `polarity=TIDAK_DISEBUT` mensyaratkan aspect; aspect tanpa polarity berarti aspek disebut. Filter analisis hanya menyertakan hasil terkini; pending tidak dianggap tidak-disebut atau bebas keluhan. Tanggal memakai reviewed_at pada zona UI, interval inklusif tanggal dikonversi ke rentang UTC setengah terbuka; unknown date tidak lolos filter tanggal.

### Impor dan duplikasi operasional

- CSV UTF-8 (BOM diterima), JSON array, JSONL per baris; maksimal 10 MiB/10.000 record. Tolak struktur invalid; jangan mengeksekusi formula/kode. Parse bertahap/terbatas, jangan membaca upload tanpa batas.
- Kolom wajib hasil mapping: `text`, `rating`; opsional `guest_name`, `reviewed_at`, `source_review_id`, `hotel`. Label dataset yang ikut file diabaikan sebagai hasil prediksi dan dilaporkan pada preview.
- Hotel source jika ada harus cocok dengan properti aktif setelah mapping eksplisit. Tolak mixed-hotel file; jangan mengganti semua nama hotel menjadi HOTELINS. Korpus benchmark tidak diimpor otomatis.
- Preview menunjukkan baris valid/invalid/duplikat dan alasan. Commit memasukkan baris valid serta mencatat invalid/duplikat; tidak silent drop. Parsing file rusak menggagalkan preview. Commit ulang token yang sama mengembalikan summary yang sama tanpa insert lagi.
- `dedup_key` impor: hash(hotel UUID, source_type, source_review_id) jika ID sumber tersedia; jika tidak, hash(hotel UUID, sumber, text normalized, rating, reviewed_at atau penanda unknown). Normalisasi dedup: Unicode NFKC, casefold, trim dan collapse whitespace; jangan buang negasi/angka. Teks normalized hanya untuk key, teks asli tetap disimpan.
- Tanpa ID/tanggal, dua tamu dapat menulis teks sama; beri peringatan potensi collision di preview. Admin dapat membedakan lewat ID sumber yang valid; jangan membuat ID acak untuk menghindari peringatan tanpa bukti.
- Gunakan unique constraint untuk balapan impor; commit batch dan Review+job atomik dalam transaksi yang sama. Summary memenuhi total = accepted + duplicate + invalid. Waktu commit 10.000 baris diukur terpisah dari target NFR 1.000.
- Ekspor CSV menetralisasi awalan formula `=`, `+`, `-`, `@`, tab/CR pada field teks; ekspor JSON mempertahankan data secara aman. Tidak mengekspor password/session/PII operator.

## 7. Rumus dashboard

Filter dasar menghasilkan himpunan ulasan R (satu hotel, query/rating/tanggal). Filter analisis bila dipilih mempersempit R melalui hasil terkini. N = jumlah ulasan R, C = jumlah ulasan R dengan tujuh prediksi terkini. Pending/processing/failed atau versi model lama tidak masuk C. Tampilkan coverage C/N dan jumlah masing-masing status sehingga pengguna mengetahui data yang belum dianalisis.

Untuk setiap aspek a pada C: P_a = jumlah positif, G_a = negatif, U_a = netral, T_a = tidak disebut, S_a = P_a+G_a+U_a. Wajib P_a+G_a+U_a+T_a=C.

| Statistik | Rumus dan label UI |
|---|---|
| Rating rata-rata | sum rating dalam R / N, bukan hasil join ke tujuh aspek |
| Distribusi rating | count ulasan per rating / N |
| Persentase sentimen per aspek | P_a/S_a, G_a/S_a, U_a/S_a; label penyebut jumlah penyebutan aspek |
| Proporsi aspek disebut | S_a/C; tidak sama dengan proporsi positif |
| Sentimen keseluruhan aspek | sum P_a / sum S_a dan setara negatif/netral; label `sentimen aspek`, bukan `persentase tamu` |
| Indeks kepuasan berbasis aspek | 100 * sum P_a / sum S_a; bukan skor rating atau survei kepuasan manusia |
| Aspek paling banyak dibicarakan | S_a tertinggi |
| Aspek positif terbanyak | P_a tertinggi; jika menampilkan `persentase positif tertinggi`, gunakan P_a/S_a dan tampilkan support |
| Jumlah ulasan berkeluhan | count review unik dengan >=1 aspek negatif |
| Tingkat ulasan berkeluhan | jumlah ulasan berkeluhan / C |
| Keluhan per aspek | G_a; jumlah antar-aspek boleh melebihi jumlah ulasan berkeluhan |
| Tingkat keluhan aspek | G_a/S_a; tampilkan support, bukan hanya ranking persentase |
| Perlu perhatian segera | Ulasan berkeluhan dengan rating <=2; label prioritas operasional, bukan label training |

Jika aspect dipilih, ringkasan polaritas/indeks/ranking memakai aspek terpilih; complaint=true tetap bermakna sedikitnya satu aspek negatif pada review, bukan otomatis negatif pada aspek filter. Untuk keluhan aspek tertentu gunakan aspect+polarity=NEGATIF. Jelaskan filter aktif pada UI. Polarity filter memilih review yang cocok; grafik pada review terpilih tetap menampilkan seluruh kelas dalam cakupan aspek agar tidak tautologis.

Tanpa penyebut, kembalikan `null` untuk persentase/rata-rata dan tampilkan `Belum ada data`; bukan 0% kepuasan. Hitungan 0 tetap integer 0. Simpan presisi penuh di backend, bulatkan tampilan satu desimal; total persentase dapat berbeda 0,1 karena rounding. Tie ranking diurutkan urutan aspek kanonik.

Tren mengelompokkan reviewed_at berdasarkan bulan Asia/Makassar. Unknown reviewed_at dikeluarkan hanya dari tren dan dilaporkan sebagai unknown_date_count. Jangan membuat tanggal untuk dataset riset. Tanggal impor boleh tampil dengan label `Diimpor`, tidak sebagai tanggal ulasan.

## 8. Dataset, training dan evaluasi

### Sumber dan pencegahan leakage

- `Datasets/*.jsonl` immutable. Manifest mencatat SHA-256, ukuran/jumlah record, sumber/versi, kebijakan normalisasi, exclusions, dan hash output. Tidak menghapus atau mengedit gold test/validation untuk meningkatkan skor.
- Train awal 2.480, validation 100, test 400. Duplikat train review_id 1265/1327: pertahankan ID terkecil. Train 2039 bertabrakan teks dengan test 1047: keluarkan train 2039. Hasil exact-clean yang diharapkan 2.478; bila dedup normalized menemukan tambahan, dokumentasikan seluruh perubahan dan hitung ulang, bukan memaksa angka 2.478.
- Urutan: validasi schema → buang train yang teks normalized-nya cocok dengan gold → dedup internal train dengan ID terkecil → perluas label → manifest. Kunci normalisasi untuk leakage memakai NFKC, casefold, collapse whitespace, tidak menghapus tanda baca atau negasi. Pemeriksaan tambahan tanpa tanda baca hanya untuk kandidat review manual, bukan penghapusan otomatis.
- Validation/test tetap fixed. Jika keduanya bertabrakan pada pemeriksaan baru, catat masalah dan putuskan protokol sebelum eksperimen; jangan diam-diam mengubah benchmark. Near-duplicate berbeda teks tidak dinyatakan bersih sebelum benar-benar diperiksa.
- Tidak menggunakan `dataset_merged` untuk fit vectorizer, tokenizer adaptasi, vocabulary, normalizer belajar, pseudo-label training, atau tuning: korpus tersebut memuat seluruh gold. Metadata hotel/city/rating bukan fitur prediksi baseline/IndoBERT; input keduanya hanya teks.
- Kualitas silver adalah label draft belum diverifikasi; gold verified flag sesuai sumber, tidak mengklaim anotasi ulang oleh kelompok. Dataset multi-hotel digunakan untuk riset, bukan ulasan operasional hotel demo.
- Sumber data: https://data.mendeley.com/datasets/9vhzg5wkf9/1 dan datasheet https://github.com/robotumbel/IndoHotelABSA/blob/main/docs/datasheet.md . Catat lisensi/atribusi dan perbedaan ketentuan sumber sebelum redistribusi; repository proyek saat ini publik sesuai keputusan di `PLANNING.md`. Jangan menerbitkan raw review ke GitHub tanpa pemeriksaan izin.

### Protokol eksperimen awal yang dibekukan

- Seed utama 42; seed tambahan 17 dan 2026 untuk konfigurasi terpilih jika resource tersedia. Laporkan jumlah run sebenarnya; tanpa tambahan seed tidak ada klaim mean±std lintas seed.
- Baseline: satu TF-IDF word vectorizer, tujuh LR multiclass. Grid kecil ngram=(1,1)/(1,2), C=0.5/1.0/2.0, class_weight=None/balanced; min_df=2, max_features=30000, max_iter=2000. Pilih satu konfigurasi bersama berdasarkan mean tujuh macro-F1 validation; log convergence warning sebagai kegagalan yang perlu ditangani, bukan diabaikan.
- Baseline preprocessing utama: normalisasi Unicode/whitespace, casefold, URL menjadi token; pertahankan negasi, angka, dan kata aspek. Jalankan satu ablation stopword removal+stemming sesuai rancangan awal, dengan whitelist negasi (`tidak`, `bukan`, `belum`, `jangan`, `kurang`, `gak`, `nggak`). Catat resource/version stemmer. Pilih jalur preprocessing menggunakan validation, bundel dengan model. Perubahan dari laporan dijelaskan dalam metodologi.
- IndoBERT: checkpoint base-p1 dan revision hash dipin; tokenizer checkpoint yang sama. Satu encoder, dropout 0.1, tujuh head linear 4 output, mean cross-entropy ketujuh aspek termasuk tidak disebut. Tidak menggunakan sigmoid untuk empat kelas saling eksklusif pada satu aspek.
- Grid awal IndoBERT learning_rate=2e-5/3e-5, epoch maksimum 5, early stopping patience 2 pada mean macro-F1 validation, AdamW weight_decay=0.01, max_length=256, effective batch size=16. Jika OOM gunakan microbatch lebih kecil + gradient accumulation, catat perubahan. Preprocessing minimal NFKC/whitespace; jangan stemming/stopword removal. Laporkan truncation rate per split; keputusan max_length lanjutan hanya berdasarkan train/validation.
- Fitur/vectorizer di-fit train saja; validation untuk pemilihan, test untuk evaluasi final. Manifest dan daftar konfigurasi dibekukan sebelum test dibuka untuk evaluasi. Pemeriksaan integritas test bukan izin tuning dari test.
- Metrik primer: macro-F1 empat label eksplisit per aspek, zero_division=0, serta rata-rata aritmetika tujuh aspek. Laporkan support dan precision/recall/F1 per kelas serta confusion matrix 4x4. Zero-support ditandai; misalnya netral Kebersihan pada test tidak dapat dinilai sebagai kemampuan mengenali contoh netral. Jangan membandingkan angka yang satu memakai tiga kelas dan yang lain empat kelas.
- Metrik tambahan boleh berupa accuracy dan F1 deteksi aspek disebut/tidak disebut, selalu diberi definisi. Error analysis memakai kasus nyata tanpa membocorkan identitas, tidak menghasilkan contoh/metrik penelitian fiktif.
- Catat configuration, dataset hash, commit, dependency versions, hardware, seed, waktu training/inference, peak memory, checkpoint yang dipilih, dan alasan. Perbandingan deployment mengikuti PLANNING bagian 3; hasil test tidak menentukan model ulang.

### Artefak model dan command target

Bundle `artifacts/models/<version>/` memuat `manifest.json` (schema/model version, backend, label order, preprocessing version, training dataset hashes, code commit, dependency versions), model weights/vectorizer/tokenizer yang diperlukan, dan checksums. Version folder immutable, contoh `baseline-v1`; jangan overwrite versi yang sudah dipakai demo. Hanya load artefak tepercaya yang dibuat tim atau sumber terverifikasi; pickle/joblib bukan format aman untuk upload pengguna.

Target CLI setelah M1–M3 tersedia, dijalankan dari root pada environment training terkunci:

```text
python -m ml.data --raw-dir Datasets --out-dir data/processed --manifest data/manifests/v1.json
python -m ml.train_baseline --config ml/configs/baseline.json
python -m ml.train_indobert --config ml/configs/indobert.json
python -m ml.evaluate --model-dir artifacts/models/baseline-v1 --split val
# --split test hanya setelah configuration/model selection dibekukan.
```

Implementasi wajib memberi bantuan `--help`, validasi manifest, dan exit code bukan nol untuk kegagalan. Ini kontrak CLI target, belum perintah yang terverifikasi berjalan. Download model awal dilakukan eksplisit saat persiapan training; inference runtime offline tanpa unduhan tersembunyi.

File model besar, raw predictions, processed data, cache HF, notebook output dan checkpoint tidak masuk Git. Manifest/config/metrics agregat masuk Git; model bundle dibagikan melalui GitHub Release privat atau folder artefak bersama dengan checksum dan prosedur pengambilan. Dataset sumber tetap lokal; jika raw dataset belum dilacak Git, jangan otomatis menambahkannya pada F1.

## 9. GitHub, review, dan database migrations

1. `main` adalah branch rilis dan dilindungi CI; visibilitas repository mengikuti keputusan terbaru di `PLANNING.md` (saat ini publik). Gunakan branch integrasi `sprint-N` dan branch pendek `feature/<ID>-<topik>`, `fix/<ID>-<topik>`, atau `docs/<ID>-<topik>` bila diperlukan. Jangan membuat branch jangka panjang per anggota.
2. `PLANNING.md` adalah papan status tugas. Tidak perlu membuat issue GitHub untuk setiap task; buat issue untuk bug, blocker, atau perubahan lintas modul yang perlu keputusan/koordinasi. Cantumkan ID task pada branch/PR/commit bila ada. Kerjakan task yang dependensinya siap. Tugas sprint berikutnya boleh dimulai paralel bila tidak menghambat gate aktif; pekerjaan itu tidak mengubah status atau bukti gate sebelumnya.
3. Commit singkat: `feat(reviews): validasi rating dan idempotensi`, `test(analysis): tolak hasil versi lama`. Commit tidak memuat password, .env, model, raw dataset, atau file pribadi.
4. PR cukup mencantumkan task/sprint, ringkasan perubahan, command dan hasil test, serta blocker; tambahkan dampak schema/API dan screenshot bila relevan. Review PR rutin dianjurkan, bukan syarat task selesai. Minta review pemilik terkait sebelum merge untuk perubahan kontrak/schema/API, migration, auth/keamanan, concurrency, atau file lintas modul.
5. Untuk perubahan rutin, merge ke `sprint-N` setelah tes pemilik lulus dan CI hijau bila tersedia. Gate ditutup berdasarkan kriteria dan bukti di PLANNING pada branch integrasi; sesudahnya koordinator membuat satu PR `sprint-N` → `main` untuk promosi. CI harus hijau dan approval mengikuti proteksi branch yang benar-benar aktif. Jangan push langsung/force-push ke `main`.
6. Sinkronkan branch dengan `sprint-N` sebelum integrasi. Jangan mengubah file milik anggota lain tanpa koordinasi dan pemeriksaan pemilik terkait. Bug dicatat singkat dengan langkah reproduksi dan hasil harapan/aktual; pemilik modul memperbaiki dan penemu atau pemilik mengetes ulang.
7. Konflik diselesaikan dengan memahami kedua perubahan, menjalankan test terkait, dan meminta reviewer bila intent tidak jelas. Jangan memilih seluruh ours/theirs secara membabi buta. Jangan reset/hapus pekerjaan anggota lain.
8. Setiap app memiliki pemilik migration. Generate migration dari perubahan models, review SQL/data impact, lalu commit models+migration bersama. Jangan edit migration yang sudah merged/applied; buat migration baru. Konflik nomor migration ditangani Django merge migration setelah mengecek dependensi.
9. CI menjalankan makemigrations --check, migrate pada DB bersih, tests dan Ruff. Test row-lock memakai `TransactionTestCase`/connection terpisah; Django TestCase biasa dapat menyembunyikan masalah transaksi. Database setiap laptop terpisah; jangan memakai satu DB development bersama.
10. Data migration produksi memerlukan backup dan rollback plan yang konkret. Jangan menggunakan `flush`, DROP DATABASE, atau `docker compose down -v` sebagai solusi rutin.

## 10. Testing, keamanan, dan Definition of Done

| Area | Bukti minimum |
|---|---|
| Data/ML | schema label, empty labels, duplicate/overlap, mapping classes_, fit train-only, model reload dan fixed-label metrics |
| Auth/input | login/logout, unauthorized/forbidden, CSRF, XSS escaping, rating invalid, teks kosong/panjang, replay/konflik key |
| Queue | satu job per review, concurrent claim, lease expiry, retry exhaustion, crash, edit/delete saat inference, atomic tujuh hasil |
| Import/export | format/encoding, size/row limit, mixed hotel, partial rows, replay commit, duplicate race, formula injection CSV |
| Analytics | fixture hitung manual, multiple aspects, rating tidak terduplikasi, penyebut nol, pending/stale, date unknown, filters pasangan sama |
| UI | 14 halaman, kondisi kosong/gagal/loading, keyboard/labels, mobile 360px dan desktop, integrasi endpoint nyata |
| Deployment | clean build/start, migrate, restart/persistensi, model missing/corrupt, backup/restore, external HTTPS smoke, NFR benchmark |

Pilih hanya test yang berkaitan dengan perubahan task; pemilik menjalankan dan mencatat hasilnya. Test lintas modul, security, migration, dan concurrency tetap memerlukan cakupan integrasi yang sesuai. Suite penuh dijalankan saat integrasi atau penutupan gate, bukan untuk setiap edit kecil.

Tidak perlu test yang hanya menyalin implementasi atau snapshot kosmetik setiap teks. Tambahkan test perilaku saat mengubah kontrak, bug, transaksi, keamanan, atau logika data. Assertion ML tidak mengharuskan model menebak semua contoh dengan benar; pisahkan contract correctness dari pengukuran kualitas.

CI tidak men-training IndoBERT atau mengunduh model besar; gunakan fixtures dan stub hanya untuk unit/integration plumbing. Sebelum release wajib smoke test dengan bundle nyata terpilih. Seluruh klaim hasil menyebut command/environment dan bukti; planned/skipped/failed berbeda dari passed.

Secrets disimpan di `.env` lokal/secret platform, contoh hanya placeholder. Django password hashing/session/CSRF bawaan digunakan; tidak membuat kriptografi sendiri. Log berisi ID/kode error/latensi, bukan password/session/raw review. DEBUG off di produksi, secure cookies dan HTTPS, database tidak diekspos publik. Upload hanya parser data yang dibatasi, tidak boleh menjadi path file/artefak model bebas.

DoD task: output konkret tersedia, pemilik menjalankan tes relevan dan mencatat hasil, CI lulus bila tersedia, serta tidak ada secret/data terlarang. Review bukan syarat untuk task rutin; perubahan berisiko atau lintas modul mengikuti review di bagian 9. Fitur akhir tetap membutuhkan integrasi nyata; UI fixture atau model stub belum berarti FR selesai. Pemilik memperbarui status/bukti di `PLANNING.md`; tugas induk selesai setelah subtugasnya selesai, dan sprint berganti setelah gate bagian 6 terbukti. Jika NFR gagal, laporkan gagal dan tindak lanjut; jangan menurunkan ambang tanpa persetujuan resmi.

## 11. Docker, dokumentasi, dan akademik

Spesifikasi service, mount, env dan startup normatif terdapat pada PLANNING bagian 9. Tidak menambah service tanpa alasan dan keputusan tim. Semua anggota menggunakan image/lockfile yang sama, bukan `pip install` ad hoc di container berjalan. Perubahan dependency membutuhkan rebuild dan CI. Command test/lint memakai image development; image produksi memakai runtime dependencies.

Setelah task selesai, owner memperbarui status/bukti di `PLANNING.md` dan mencatat kontribusi secara ringkas di `docs/contributions.md` bila tersedia (task, output, command/hasil test, PR jika ada). Reviewer dicatat hanya bila memang dilakukan. README diperbarui bila cara run berubah; RULES bila kontrak berubah; AGENTS bila prosedur agent berubah. Satu task tidak selesai hanya karena dokumen menyebutnya selesai.

Artikel final mengikuti RTM: enam bagian, IEEE conference A4 DOCX/PDF sesuai template dosen, bahasa Indonesia sesuai PUEBI, minimal 10 artikel kredibel yang benar-benar dibahas, pembahasan hasil dan further works berbasis temuan, peran dan kontribusi setiap anggota, evaluasi diri tim, dan peer-review. Pembagian bagian artikel ada di PLANNING Sprint 4. Anggota menulis sendiri dan wajib mampu menjelaskan modulnya secara lisan. RTM menyatakan tulisan tidak dibuat dengan bantuan AI serta ambang AI dan similarity masing-masing <15%; jangan memakai angka ambang sebagai izin menghasilkan artikel otomatis atau menjanjikan lolos detector. Bantuan agent untuk artikel dibatasi pada pemeriksaan sumber, metodologi, hasil perhitungan dan umpan balik yang diizinkan dosen; jangan menghasilkan naskah final siap submit tanpa dasar izin yang jelas.

Tidak mengarang eksperimen, respons UAT, angka performa, citation, hasil Turnitin, persetujuan dosen atau status deployment. Rujukan yang tercantum harus benar-benar dipakai dan metadata diverifikasi. Penulisan dokumentasi engineering ini tidak diklaim sebagai artikel akademik.
