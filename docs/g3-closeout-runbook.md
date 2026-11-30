# Runbook penutupan G3 — A1, A4, A5

Dokumen ini adalah **panduan kerja, bukan laporan hasil**. Status tugas dan kriteria gate tetap mengikuti [PLANNING.md](../PLANNING.md), sedangkan skenario dan ambang mengikuti [test-plan.md](../reports/testing/test-plan.md) serta [RULES.md](../RULES.md). Per 1 Desember 2026, G3 masih terbuka. Jangan menandai tugas lulus dari rencana, readiness lokal, tes otomatis, atau laporan anggota lain tanpa memeriksa bukti yang diminta.

## Urutan yang dapat berjalan paralel

| Mulai | Pemilik | Hasil antara dan dependensi |
|---|---|---|
| Segera | A5 | Putuskan host/domain dan cara terminasi TLS; setelah HTTPS eksternal stabil, mulai probe 60 detik selama tujuh hari. D2.3 berjalan terpisah di stack test. Provider belum diputuskan; catat keputusan sebelum deployment. |
| Paralel | A1 | Jalankan Q1.3 pada kasus yang siap; siapkan persetujuan, responden dan data sintetis untuk Q2.1. Sesi UAT hanya bersama responden yang setuju. |
| Setelah worker siap | A4 | Cocokkan dahulu bukti Q2.2 lama; lengkapi pemeriksaan hasil model nyata hanya bila bukti belum memadai, lalu minta A1 meninjau. |
| Setelah bukti masuk | A1 | Susun D2.4 dari hasil A5/A4/A3 dan tujuh hari probe yang benar-benar tercatat. |

Untuk setiap eksekusi, catat **tanggal dan zona waktu, branch/commit, lingkungan, perintah atau langkah, hasil aktual, tautan bukti, pemilik, serta status `lulus` / `gagal` / `belum dilakukan`**. `Gagal` berarti pemeriksaan dijalankan dan tidak memenuhi kriteria; `belum dilakukan` berarti tidak ada eksekusi atau prasyarat belum tersedia. Perbaikan dicatat dengan ID temuan dan retest; jangan menghapus hasil gagal historis. Jangan menaruh kredensial, identitas responden, data tamu produksi, raw prediction, atau bundle model di Git.

## A5 Chokro — deployment, uptime, dan benchmark

### D2.1: HTTPS eksternal dan probe tujuh hari

**Prasyarat.** A5 bersama koordinator memilih host, domain, dan terminasi TLS yang disetujui; keputusan, penanggung jawab, akses, dan tanggal dicatat di `docs/deployment.md` sebelum deployment. File itu belum ada: buat saat keputusan nyata tersedia. Gunakan bundle tepercaya yang cocok dengan versi model aktif dan backup sesuai [panduan A3](backup-restore.md). [Pengaturan produksi](../config/settings/prod.py) sudah mengatur `DEBUG=False`, redirect HTTPS, dan cookie aman; [Compose utama](../compose.yaml) hanya memublikasikan web pada `127.0.0.1:8000`, sehingga perlu jalur TLS dari host/ingress yang dipilih. Jangan menambah service Compose atau membuka DB ke publik tanpa keputusan arsitektur.

1. Siapkan secret di luar Git, hostname/CSRF origin yang tepat, bundle model read-only, dan prosedur backup/rollback. Catat commit, image, versi model, host/domain, serta konfigurasi TLS tanpa nilai secret di `docs/deployment.md`.
2. Deploy pada host yang dipilih; dari **perangkat atau jaringan di luar host**, periksa sertifikat valid, redirect HTTP ke HTTPS, halaman utama dan `/health/ready/`. Di host, cek worker `check_worker`, restart yang tetap hidup, dan DB yang tidak terpublikasi. Simpan waktu, URL publik, status, dan bukti yang tidak membocorkan secret.
3. Segera setelah deployment stabil, mulai probe HTTPS `/health/ready/` tiap 60 detik selama **tujuh hari penuh**. Simpan timestamp, status/timeout, dan latensi setiap probe dari luar host; catat awal/akhir periode, total probe terjadwal, berhasil, gagal, serta celah pengamatan. Sebagai acuan tujuh hari tanpa celah memuat 10.080 interval satu menit. Jangan menghapus kegagalan atau memilih ulang jendela hanya untuk menaikkan uptime.
4. Serahkan log/ringkasan probe kepada A1 untuk NFR-05 di D2.4. Uptime dihitung dari probe berhasil dibagi seluruh interval yang seharusnya terpantau × 100%; laporkan probe gagal dan interval tanpa data secara terpisah. Periode kurang dari tujuh hari atau celah data berarti **parsial**, bukan lulus tujuh hari.

**Keputusan.** D2.1 lulus hanya bila HTTPS/sertifikat dan readiness terbukti dari luar host, worker siap, serta bukti probe tujuh hari lengkap dan uptime memenuhi target [NT-05](../reports/testing/test-plan.md) **≥99%**. Respons `localhost` 200 atau `check_worker` saja belum cukup. Tulis `gagal` untuk sertifikat/endpoint/probe yang gagal; tulis `belum dilakukan` bila host/domain belum diputuskan atau deployment belum dimulai. **Bukti:** `docs/deployment.md` (buat setelah keputusan), log probe yang aman di `reports/testing/` dan ringkasan NFR-05 di `reports/testing/nonfunctional.md` (dibuat A1 setelah data ada). **Blocker:** keputusan host/domain → koordinator/pemilik host; model/mount → A2; backup/DB → A3; rumus/laporan NFR → A1.

### D2.3: 1.000 ulasan, bukan benchmark M4.1

**Prasyarat.** Gunakan prosedur [stack test disposable terisolasi](../README.md) dengan [compose.test.yaml](../compose.test.yaml), project/env/volume baru khusus `hotelins-d23-1000`, data ulasan **sintetis**, dan bundle model yang telah diverifikasi. Periksa nama project, volume, network, port, model, dan mount read-only sebelum `up`. Contoh README memakai baseline; sesuaikan versi/bundle yang benar tanpa memakai DB, akun, atau secret development/produksi. [Skrip benchmark M4.1](../scripts/benchmark_models.py) dan [laporannya](../reports/experiments/resource-benchmark.md) berisi 95 ulasan dan **tidak menggantikan D2.3**.

1. Tetapkan sebelum run: spesifikasi hardware, commit/image, versi dan hash model, jumlah worker/thread, panjang dan sumber teks sintetis, concurrency, warm-up, cold/warm, serta titik awal/akhir pengukuran. Simpan parameter agar run dapat diulang.
2. Jalankan workload **tepat 1.000 ulasan** pada stack test; verifikasi jumlah diterima, job selesai/gagal, tujuh aspek per hasil, dan versi model. Jangan menyimpulkan semua selesai hanya dari respons submit yang asinkron.
3. Ukur dan simpan waktu penerimaan/submit, antrean, inference, penyimpanan, render/dashboard, dan **total dari submit sampai hasil lengkap terlihat**. Hitung p95 per tahap dan total dengan metode yang dinyatakan; ukur p95 submit dan dashboard secara terpisah. Catat kegagalan, timeout, variasi panjang teks, cold/warm, dan resource host/worker.
4. Bandingkan total analisis **dan visualisasi 1.000 ulasan** dengan **NFR-03 asli maksimal 3 detik** pada [PLANNING.md](../PLANNING.md). Laporkan pula target engineering p95 submit ≤1 detik dan p95 dashboard ≤2 detik secara terpisah. Jika target 3 detik gagal, tulis `gagal` dan temuan; optimasi/revisi NFR memerlukan proses keputusan resmi, bukan perubahan angka di laporan.

**Keputusan.** `Lulus` hanya bila workload 1.000 lengkap dan angka terukur memenuhi kriteria yang relevan; `gagal` bila run lengkap melampaui target atau hasil tidak lengkap; `belum dilakukan` bila workload/lingkungan belum siap. Jangan memakai latensi dua contoh smoke atau hasil 95 job untuk klaim NFR-03. **Bukti:** parameter, agregat, log waktu tanpa teks ulasan mentah, serta temuan di `reports/testing/benchmarks/` ([direktori bukti](../reports/testing/benchmarks/)); A1 merangkum NT-03 di `reports/testing/nonfunctional.md` setelah menerima hasil. **Blocker:** bundle/versi → A2; query/DB → A3; angka dan interpretasi NFR → A1; keputusan revisi target → koordinator/dosen.

## A1 Guna — black-box, UAT, dan NFR

### Q1.3: black-box final dan retest

**Prasyarat.** Pakai branch integrasi aktif dengan commit dicatat, stack dan akun uji yang aman, [kasus T-01–T-19](../reports/testing/test-plan.md), serta [riwayat Q1.2](../reports/testing/fr-execution.md). Laporan G2 di [integration.md](../reports/testing/integration.md) membantu memilih kasus yang masih parsial, tetapi smoke otomatis tidak otomatis meluluskan pemeriksaan black-box final.

1. Daftar kasus T-01–T-19 dan bukti yang sudah ada; prioritaskan yang parsial/belum diuji serta alur hasil model nyata, impor, hak akses, dan tampilan hotel. Jangan menghapus tabel/hasil historis Q1.2.
2. Jalankan tiap kasus pada data sintetis dan role yang sesuai. Untuk setiap kasus catat input, hasil harapan, hasil aktual, tanggal, branch/commit, dan bukti layar/API/DB yang relevan. Tandai **lulus**, **gagal**, atau **belum dijalankan** per kasus; pisahkan tes otomatis dari observasi browser.
3. Untuk kegagalan, catat langkah reproduksi dan pemilik modul, minta perbaikan, lalu jalankan retest pada commit perbaikan. Simpan hasil awal dan hasil retest sebagai addendum bertanggal di [fr-execution.md](../reports/testing/fr-execution.md).

**Keputusan.** Q1.3 selesai bila seluruh kasus yang diwajibkan punya hasil nyata dan retest bug blocking tercatat. `Gagal` tetap terlihat sampai retest lulus; `belum dilakukan` bila lingkungan/kasus belum dijalankan. **Bukti:** addendum Q1.3 di `reports/testing/fr-execution.md`, tautan ke screenshot/log yang aman, dan ID bug. **Blocker:** A3 untuk auth/review/impor, A4 untuk halaman/form, A5 untuk worker/analitik; A1 mencatat koordinasi dan retest, bukan mengubah modul pemilik lain.

### Q2.1: UAT-01–UAT-10 bersama responden

**Prasyarat.** Aplikasi stabil, akun staf uji dan data sintetis siap. Pakai [skenario dan peran UAT-01–UAT-10](../reports/testing/test-plan.md). Undang minimal responden sesuai peran sasaran yang benar-benar tersedia; jelaskan tujuan, batas prediksi ABSA, penggunaan data, dan minta persetujuan **sebelum** sesi. Jangan menulis nama, kontak, kredensial, atau kutipan yang mengidentifikasi responden ke Git.

1. Siapkan lembar tugas publik UAT-01–03 dan admin UAT-04–10, persetujuan, serta cara mencatat waktu/temuan. Gunakan pseudonim peran; jangan memakai akun/data produksi.
2. Biarkan responden mencoba tugas sesuai perannya tanpa memandu jawaban. Catat hasil aktual per skenario: berhasil/gagal/tidak dicoba, kendala yang terlihat, dan umpan balik responden dengan identitas dianonimkan.
3. Setelah sesi, hitung jumlah responden yang benar-benar ikut, cakupan skenario, masalah blocking, dan keterbatasan sampel. Minta pemilik modul memperbaiki bug, lalu retest bila ada. Simpan di `reports/testing/uat.md` **hanya setelah sesi nyata**; file hasil ini belum ada.

**Keputusan.** `Lulus` hanya untuk skenario yang benar-benar berhasil dicoba responden yang setuju; `gagal` untuk tugas yang dicoba tetapi tidak berhasil; `belum dilakukan` bila belum ada responden/persetujuan atau skenario tidak dicoba. Jangan mengubah Selenium atau jawaban anggota menjadi UAT. **Bukti:** `reports/testing/uat.md` (buat setelah sesi), rekap anonim dan temuan. **Blocker:** rekrutmen/jadwal/izin → koordinator; masalah UI → A4; backend → A3; hasil analitik/worker → A5.

### D2.4: laporan NFR-01–08 setelah data masuk

**Prasyarat.** Cocokkan metode/ambang [NT-01–NT-08](../reports/testing/test-plan.md) dengan bukti aktual. Gunakan regresi backend Q1.4 untuk NT-01/02/04/06 bila cakupannya cocok; hasil [D2.3](../reports/testing/benchmarks/) untuk NT-03; log tujuh hari D2.1 untuk NT-05; dan [usability A4](../reports/testing/usability.md) untuk NT-07/08. Jangan menyalin status lulus dari laporan lain tanpa memeriksa run, commit, dan kesesuaian kasus.

1. Buat matriks NFR-01–08: kriteria, sumber bukti, periode/lingkungan, hasil numerik atau observasi, dan status `lulus` / `gagal` / `parsial` / `belum dilakukan`.
2. Untuk NFR-05 tulis awal/akhir pengamatan, interval 60 detik, jumlah terjadwal/berhasil/gagal/tanpa data, durasi outage, rumus uptime, dan keterbatasan. Tujuh hari yang belum lengkap tetap parsial; target ≥99% tidak boleh disimpulkan dari readiness sesaat.
3. Untuk NFR-03 kutip total 1.000 ulasan/3 detik **apa adanya** serta p95 tambahan secara terpisah. Catat gagal/parsial, sebab, rencana tindak lanjut, dan keputusan revisi resmi bila ada. Simpan laporan di `reports/testing/nonfunctional.md` setelah bukti masuk; file belum ada.

**Keputusan.** D2.4 siap ditinjau bila delapan NFR memiliki hasil aktual dan bukti sumber tertaut; blocker atau bukti yang belum masuk membuat laporan tetap parsial. Kegagalan target tetap `gagal`, tidak ditulis lulus. **Bukti:** `reports/testing/nonfunctional.md` dan sumber asli tiap NFR. **Blocker:** log/probe/benchmark → A5; review UI → A4; regresi/DB → A3; keputusan target → koordinator/dosen.

## A4 Gek — Q2.2 dan hasil model nyata di UI

**Prasyarat.** Periksa [status Q2.2 di PLANNING](../PLANNING.md), [laporan usability](../reports/testing/usability.md), [closeout G2 di integration.md](../reports/testing/integration.md), dan [bukti browser G2](../reports/testing/g2-ui-walkthrough.json). `usability.md` masih menandai verifikasi versi model belum dilakukan, sedangkan addendum closeout G2 menyebut Selenium menampilkan tujuh aspek dan `model_version=indobert-m23`. Ini **perbedaan catatan yang harus diperiksa**, bukan izin menandai Q2.2 selesai. Bukti responsif/keyboard dan [screenshot Q2.2](../reports/testing/q22-screenshots/) sudah tersedia.

1. Cocokkan tanggal, branch/commit, lingkungan, model aktif, URL detail, screenshot/log, dan pembersihan data pada kedua laporan. Catat bukti mana yang benar-benar mendukung Q2.2 dan mana yang hanya smoke G2. Bila bukti lama cukup dan dapat ditelusuri, tambahkan rujukan bertanggal pada `reports/testing/usability.md`; jangan mengulang tes hanya untuk mengganti catatan.
2. Bila bukti kurang, gunakan stack **development/test** dan akun sementara: pastikan worker `check_worker` ready, kirim satu ulasan sintetis lewat aplikasi, tunggu job `done`, lalu buka `/dashboard/reviews/<uuid>/` sebagai staf. Pastikan `model_version=indobert-m23`, tepat tujuh aspek kanonik, dan tidak ada error tampilan. Ambil screenshot yang memperlihatkan hasil; cek lagi pada 360 px dan 1366 px bila tampilan berubah. Bundle hanya terpasang di **worker**; jangan menjalankan loader model dari service web.
3. Catat branch/commit, waktu, langkah, hasil, screenshot, dan ID data uji di [usability.md](../reports/testing/usability.md). Hapus **hanya** akun/ulasan sintetis yang dibuat untuk pemeriksaan, verifikasi cleanup, dan jangan mencatat kredensial atau ulasan tamu nyata.
4. Minta A1 meninjau bukti, interpretasi, dan keterbatasan. Catat temuan/review A1 secara nyata; permintaan review bukan approval otomatis.

**Keputusan.** Q2.2 `lulus` bila bukti responsif/keyboard, tampilan hasil model nyata, dan review A1 terpenuhi pada branch integrasi yang benar. `Gagal` bila versi/jumlah aspek/akses/tampilan tidak cocok; `belum dilakukan` bila bukti tidak dapat ditelusuri atau worker belum siap. **Bukti:** `reports/testing/usability.md`, screenshot terpilih di `reports/testing/q22-screenshots/`, dan rujukan G2 yang telah diverifikasi. **Blocker:** worker/bundle/status → A5; API/detail → A3; tampilan/aksesibilitas → A4; review → A1.

## Keputusan penutupan G3

Setelah hasil A1/A4/A5 berada di branch integrasi, cocokkan lagi seluruh kriteria [Gate G3](../PLANNING.md): freeze dan metrik test tertelusur, FR/UAT/usability, HTTPS dari luar host, backup/restore, serta NFR yang diukur dan dilaporkan jujur. A1 memperbarui status tugas di PLANNING **hanya setelah** output/bukti dan review yang disyaratkan benar-benar ada. Cantumkan blocker spesifik beserta pemilik dan langkah berikutnya; bila satu kriteria belum terpenuhi, G3 tetap terbuka. Artikel dan paket Sprint 4 ditangani terpisah sesuai aturan akademik proyek.
