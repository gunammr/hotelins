# Arsip status sprint PLANNING (per 2026-11-30)

Salinan utuh bagian 6 PLANNING sebelum disederhanakan pada 2026-11-30: checklist Sprint 0–4 dengan catatan bukti, audit G0/G1, dan langkah penutupan G0. Disimpan sebagai riwayat; status terkini ada di PLANNING bagian 6.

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

