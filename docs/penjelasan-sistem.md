# Penjelasan sistem HOTELINS

Dokumen ini menjelaskan cara kerja aplikasi dengan bahasa sehari-hari. Status pekerjaan mengikuti [PLANNING.md](../PLANNING.md), sedangkan aturan teknis yang mengikat ada di [RULES.md](../RULES.md). Ringkasan ini memakai keadaan branch `sprint-3` pada 1 Desember 2026; catatan uji dan angka di bawah mempunyai tautan sumber.

## 1. Masalah yang diselesaikan

Sebuah hotel menerima ulasan tamu berupa teks bebas. Rating bintang saja tidak menjelaskan bagian mana yang dipuji atau dikeluhkan. HOTELINS menyediakan situs **untuk satu hotel**: tamu melihat informasi hotel dan mengirim ulasan, sedangkan staf melihat ulasan serta ringkasan sentimen untuk tujuh aspek. Contoh: satu ulasan bisa memuji lokasi tetapi mengeluhkan pelayanan.

HOTELINS tidak mengurus booking, pembayaran, prediksi harga/okupansi, atau banyak hotel. Data riset untuk melatih model terpisah dari ulasan operasional yang tampil di situs. Ulasan dan hasil contoh dari `seed_demo` adalah **data fiksi untuk demo**, bukan tanggapan tamu atau UAT nyata. Lihat [README](../README.md) untuk cara menjalankan dan [provenance data](dataset-provenance.md) untuk batas penggunaan dataset.

## 2. Siapa memakai apa

| Pengguna | Yang dapat dilakukan | Halaman utama |
|---|---|---|
| Pengunjung/tamu | Melihat profil dan kamar, membaca/filter ulasan, mengirim teks ulasan beserta rating | Beranda `/`, hotel `/hotel/`, kamar `/rooms/`, ulasan `/reviews/`, form `/reviews/new/` |
| Staf hotel | Login; mengelola profil hotel, fasilitas, kamar dan galeri; melihat, mengubah, menghapus atau mencoba ulang analisis ulasan; preview/impor/ekspor data; melihat dashboard | Login `/accounts/login/`, dashboard `/dashboard/` dan menu di bawahnya |

Tamu tidak perlu membuat akun. Akun staf menggunakan login Django; tidak ada registrasi admin publik. Daftar URL dan langkah membuat akun staf ada di [README](../README.md). Rancangan layar dan state ada di [peta UI](ui-map.md).

## 3. Perjalanan satu ulasan

1. **Tamu mengirim ulasan.** Form memeriksa rating dan panjang teks. Server memvalidasi lagi; hasil valid membuat satu `Review` dan satu `AnalysisJob` dalam satu transaksi. Pengiriman ulang dengan kunci idempotensi yang sama tidak menggandakan ulasan. Lihat [service ulasan](../apps/reviews/services.py), [API publik](../apps/reviews/api.py), dan [uji alur](../tests/integration/test_review_flow.py).
2. **Web langsung memberi respons.** Prediksi model tidak dijalankan di proses request. Ulasan dapat berstatus menunggu atau sedang diproses, sehingga tamu tidak perlu menunggu model selesai untuk menerima hasil kirim.
3. **Worker mengambil job.** Proses terpisah mengunci job singkat di PostgreSQL, lalu melepas transaksi sebelum menjalankan model. Jika worker terhenti, job dapat diambil lagi sesuai lease/retry. Kode ada di [protokol job](../apps/analysis/jobs.py) dan [loop worker](../apps/analysis/worker.py).
4. **Model membaca teks ulasan.** Bundle model dimuat hanya oleh worker dari folder lokal yang dipasang baca saja. Model menghasilkan tepat tujuh aspek; tiap aspek mempunyai satu kelas sentimen. Loader ada di [ml/inference.py](../ml/inference.py) dan [prediktor IndoBERT](../ml/indobert_predictor.py). Bundle terlatih tidak disimpan di Git.
5. **Hasil disimpan dan ditampilkan.** Worker memastikan job, versi ulasan, dan token claim masih cocok sebelum menyimpan hasil. Jika ulasan sudah diedit atau dihapus, hasil lama tidak boleh menimpa keadaan baru. Detail admin menampilkan aspek dan `model_version`; dashboard mengambil hasil terkini melalui [service analitik](../apps/analytics/services.py) dan [endpoint JSON](../apps/analytics/api.py).

**Contoh sederhana:** teks “Lokasinya dekat pantai, tetapi pelayanan lambat” dapat berisi sentimen berbeda untuk `LOKASI` dan `PELAYANAN`. Ini hanya ilustrasi makna aspek, **bukan hasil prediksi yang diklaim dari model**.

## 4. Apa yang diprediksi model

Tujuh aspek baku adalah **lokasi, kebersihan, pelayanan, kamar dan fasilitas, harga, makanan dan minuman, serta fasilitas pendukung**. Untuk tiap aspek ada empat kemungkinan: `POSITIF`, `NEGATIF`, `NETRAL`, atau `TIDAK_DISEBUT`. `TIDAK_DISEBUT` berarti ulasan tidak membahas aspek tersebut; artinya berbeda dari `NETRAL`. Satu ulasan selalu menghasilkan tujuh entri aspek unik, tetapi sistem tidak membuat satu label “sentimen keseluruhan” palsu. Definisi persisnya ada di [kontrak label](../ml/schema.py).

Tim menguji dua pendekatan: baseline **TF-IDF + logistic regression** dan **IndoBERT**. A1 lebih dulu memeriksa dan membersihkan data; A2 melatih serta mengevaluasi model. Pemilihan model memakai validation dan batas resource sebelum split test dibuka. [Keputusan model](../reports/experiments/model-selection.md) memilih `indobert-m23`; [hasil test gold](../reports/experiments/test-results.md) mencatat mean macro-F1 empat kelas atas tujuh aspek **0,5655** untuk baseline dan **0,5934** untuk IndoBERT pada **400 ulasan**. Angka itu adalah hasil eksperimen yang tercatat, bukan jaminan benar untuk setiap ulasan baru. Ada kelas dengan support nol, sehingga kemampuan pada kelas tersebut belum dapat disimpulkan.

## 5. Dari hasil aspek menjadi dashboard

Dashboard menampilkan ringkasan rating, sentimen per aspek, tren, dan indikasi keluhan. **Keluhan** berarti hasil terkini mempunyai sekurangnya satu aspek `NEGATIF`. Satu rating dihitung sekali per ulasan; persentase sentimen aspek memakai jumlah penyebutan aspek, bukan jumlah semua ulasan. Ulasan yang masih pending, gagal, atau hasil dari versi model/ulasan lama tidak diam-diam dianggap `TIDAK_DISEBUT` atau bebas keluhan. Rumus resmi ada di [RULES bagian 7](../RULES.md), implementasi di [apps/analytics/services.py](../apps/analytics/services.py), dan uji hitung manual di [apps/analytics/tests.py](../apps/analytics/tests.py).

Staf dapat memfilter tampilan dan mengunduh hasil. Impor CSV/JSON/JSONL mempunyai tahap preview sebelum commit agar baris tidak valid atau duplikat terlihat; impor tidak menggunakan label dataset sebagai hasil prediksi. Kode ada di [impor](../apps/reviews/imports.py), [filter](../apps/reviews/filters.py), dan [ekspor](../apps/reviews/exports.py).

## 6. Bagian teknis, tanpa jargon berlebihan

| Bagian | Fungsi | Lokasi kode |
|---|---|---|
| Django web | Menyajikan halaman, memvalidasi input, mengatur login, menyimpan ulasan dan menyediakan API | [config](../config/), [apps/accounts](../apps/accounts/), [apps/hotels](../apps/hotels/), [apps/reviews](../apps/reviews/) |
| PostgreSQL | Menyimpan hotel, ulasan, job, hasil aspek, dan data impor secara terstruktur | [model ulasan](../apps/reviews/models.py), [model analisis](../apps/analysis/models.py), [model hotel](../apps/hotels/models.py) |
| Worker | Memproses antrean dan memanggil model di luar request web | [apps/analysis](../apps/analysis/) |
| Paket ML | Kontrak tujuh aspek, persiapan data, pelatihan, evaluasi, dan loader model | [ml](../ml/) |
| Antarmuka | Template Django, Bootstrap, CSS dan JavaScript biasa; grafik dengan Chart.js | [templates](../templates/), [static](../static/) |
| Operasional | Menjalankan db, init, web, dan worker lewat Compose; ada setting dev dan produksi | [compose.yaml](../compose.yaml), [compose.dev.yaml](../compose.dev.yaml), [settings produksi](../config/settings/prod.py) |

Session dan CSRF Django melindungi aksi web. Rute admin memerlukan akun staf; server tetap memvalidasi data meskipun form sudah memeriksa input di browser. ID ulasan operasional berupa UUID. Model tidak diunduh atau dilatih saat aplikasi dibuka. Lihat [uji regresi backend](../tests/integration/test_backend_regression.py) dan [panduan backup/restore](backup-restore.md).

## 7. Apa yang sudah dibuktikan dan apa yang belum

Pada catatan integrasi, alur nyata **submit → worker IndoBERT → tujuh aspek tersimpan → hasil terlihat di detail admin** pernah diuji di Docker; [laporan integrasi](../reports/testing/integration.md) mencatat langkah, hasil, dan batasnya. Gate G0, G1, dan G2 dinyatakan tertutup di [PLANNING](../PLANNING.md). Ada pula uji otomatis backend/ML, bukti responsif, dan benchmark **resource model** untuk 95 job. Itu cukup untuk menunjukkan prototipe fungsional.

**Gate G3 belum tertutup.** Black-box final, review usability, HTTPS dari luar host, pengukuran uptime tujuh hari, benchmark NFR-03 **1.000 ulasan/3 detik**, dan laporan NFR masih mempunyai pekerjaan terbuka. Q2.1/UAT responden dikeluarkan dari scope aktif pada 11 Desember 2026 sesuai arahan dosen yang disampaikan pengguna; skenario lama tetap arsip rencana dan tidak diklaim terlaksana. Angka 95 job model tidak menggantikan benchmark 1.000 ulasan; readiness lokal tidak membuktikan deployment publik. [Test plan](../reports/testing/test-plan.md) dan [status Sprint 3](../PLANNING.md) menjelaskan bukti yang diperlukan. Artikel/laporan final Sprint 4 juga belum tersedia di repository.

## 8. Cara menjelaskan saat demo

Mulai dari halaman publik, tunjukkan form ulasan, lalu jelaskan bahwa web menyimpan ulasan lebih dulu dan worker memprosesnya di belakang layar. Setelah job selesai, buka detail ulasan sebagai staf untuk melihat tujuh aspek dan versi model; lanjutkan ke dashboard untuk melihat agregasi. Sebutkan bahwa skor model berasal dari test gold, sementara evaluasi pengguna dan NFR operasional masih terbuka. Langkah menjalankan aplikasi dan URL ada di [README](../README.md); peran dan artefak tiap anggota ada di [peta kontribusi](kontribusi-anggota.md).
