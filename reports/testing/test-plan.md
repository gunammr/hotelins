# Rencana pengujian HOTELINS

Status: rencana kasus Q1.1. Status historis di tabel fungsional disegarkan hanya untuk T-08/T-09 berdasarkan test vector yang kini tersedia; hasil Sprint 2 lainnya dicatat di [`fr-execution.md`](fr-execution.md). Selenium dapat menjadi bukti browser smoke, tetapi bukan UAT manusia; test non-browser juga tidak menggantikan walkthrough browser.

## Dasar dan aturan pencatatan

- Kebutuhan: dokumen proyek `docs/rtm/2408561_Kelompok 3_HOTEL MANAGEMENT AND GUEST REVIEW ANALYTICS SYSTEM (1).pdf`, §3.4.1–3.4.2 dan §3.9. PDF sumber tersedia di `docs/rtm/`; traceability rinci ada di [`docs/rtm-matrix.md`](../../docs/rtm-matrix.md).
- Kontrak route, validasi, enum, dan agregasi: [`RULES.md`](../../RULES.md), bagian 4–7, 10. Uji memakai PostgreSQL untuk alur transaksi/locking sesuai kontrak.
- Rute dan implementasi perlu diperiksa pada branch integrasi yang diuji. Hasil aktual tidak disimpulkan dari kolom status historis di bawah; gunakan laporan eksekusi Q1.2.
- Test plumbing ML/worker boleh memakai fake predictor berlabel TEST; itu bukan bukti akurasi model. UAT memerlukan responden yang setuju dan tidak boleh direkayasa.
- Jika kontrak preprocessing belum menetapkan keluaran transformasi, A2 harus menetapkan test vector/config terlebih dahulu. Jangan menebak token keluaran atau mengubah teks review tersimpan.

## Kasus fungsional black-box

| ID | FR | Jenis | Skenario dan input | Hasil yang diharapkan | Modul target | Status |
|---|---|---|---|---|---|---|
| T-01 | FR-01 | Positif | Tamu membuka beranda, Tentang, dan Jenis Kamar. | Informasi hotel, fasilitas, dan tipe kamar dari data aktif tampil tanpa field kosong yang diwajibkan. | `apps/hotels/`, U1 | Belum dijalankan |
| T-02 | FR-02 | Positif | Tamu membuka daftar ulasan dengan data tersedia dan tanpa filter. | Ulasan/rating publik tampil; field admin, error worker, dan importer tidak terekspos. | `apps/reviews/`, U1 | Belum dijalankan |
| T-03 | FR-03 | Positif | Tamu tanpa login mengirim rating integer 1–5 dan teks valid. | Review tersimpan satu kali bersama job pending secara atomik; respons publik tidak menunggu inference. | `apps/reviews/`, `apps/analysis/` | Belum dijalankan |
| T-04 | FR-03 | Negatif | Kirim rating 0, 6, boolean, teks kosong, atau teks di luar batas. | Validasi menolak input; tidak ada review/job parsial; error terstruktur sesuai kontrak. | Review service/API | Belum dijalankan |
| T-05 | FR-04 | Positif | Admin preview lalu commit file CSV dan JSON valid; uji JSONL sebagai tambahan kontrak proyek. | Preview menunjukkan accepted/duplicate/invalid; commit dengan token valid menyimpan baris valid dan membuat job; replay commit tidak menggandakan data. | `apps/reviews/imports.py`, API impor | Belum dijalankan |
| T-06 | FR-04 | Negatif | Admin mengirim file rusak, struktur/kolom wajib salah, ukuran melampaui batas, atau hotel campuran. | Preview menolak atau memberi error per baris sesuai kontrak; tidak ada silent drop, crash, atau partial write sebelum commit. | Import service/API/UI | Belum dijalankan |
| T-07 | FR-05 | Positif | Admin membuat, membaca, mengubah, dan menghapus review serta memperbarui profil/fasilitas/kamar hotel. | Perubahan tersimpan dan tampil pada halaman terkait; edit review menaikkan versi dan mengganti hasil/job sesuai kontrak. | Reviews, hotels, admin forms | Belum dijalankan |
| T-08 | FR-06 | Positif | Fixture teks mengandung angka, tanda baca, Unicode, whitespace, negasi, dan URL diproses lewat baseline preprocessing; teks juga dikirim lewat submit ulasan. | `baseline_text` menghasilkan NFKC/casefold, URL token dan whitespace tunggal sambil mempertahankan angka/negasi; `Review.review_text` tetap menyimpan teks sumber. | `ml/preprocessing.py`, `apps/reviews/` | Lulus otomatis (`ml.tests.test_preprocessing`, `test_submit_stores_source_text_without_model_preprocessing`) |
| T-09 | FR-07 | Positif | Jalankan ablation preprocessing Indonesia pada fixture bercase, berpungtuasi, dengan stemming, stopword dan negasi. | Output deterministik cocok dengan vector: `membersihkan` → `bersih`, stopword `dan` hilang, negasi `tidak` tetap. | `ml/preprocessing.py` | Lulus otomatis (`ml.tests.test_preprocessing`) |
| T-10 | FR-08 | Kontrak positif | Berikan satu teks pada fake predictor TEST dengan hasil semua aspek. | Tepat tujuh aspek unik dalam urutan kanonik; aspek yang tidak disebut tetap hadir sebagai TIDAK_DISEBUT. | `ml/schema.py`, worker | Belum dijalankan |
| T-11 | FR-09 | Kontrak negatif/positif | Uji semua polaritas valid dan payload dengan kelas asing, aspek duplikat/hilang, atau NETRAL menggantikan aspek tak disebut. | Empat kelas valid diterima; nilai asing/struktur tidak lengkap ditolak; TIDAK_DISEBUT tidak disamakan dengan NETRAL. | ML contract, analysis schema | Belum dijalankan |
| T-12 | FR-10 | Positif | Admin membuka ringkasan/grafik dengan fixture analytics pada bagian “Oracle I2.1”. | Angka cocok dengan hitung manual; rata-rata rating dihitung per review, persentase sentimen memakai mention sebagai penyebut, dan null denominator ditampilkan “Belum ada data”. | Analytics service/API/UI | Belum dijalankan |
| T-13 | FR-11 | Positif | Admin membuka operational insight untuk fixture yang sama. | Ranking mengikuti support yang benar; tie memakai urutan aspek kanonik; complaint count adalah review unik, bukan jumlah aspek negatif. | Analytics service/API/UI | Belum dijalankan |
| T-14 | FR-12 | Positif | Filter ulasan menggunakan rating tertentu dan query teks. | Hanya review yang memenuhi filter diterima; pagination/total konsisten. | `apps/reviews/filters.py`, UI | Belum dijalankan |
| T-15 | FR-12 | Positif/negatif | Gabungkan `aspect` dan `polarity` pada ulasan yang memiliki beberapa aspek. | Keduanya harus cocok pada pasangan aspek-polaritas yang sama; tidak boleh cocok dari dua aspek berbeda. | Shared review filters/API | Belum dijalankan |
| T-16 | FR-12 | Positif | Filter `complaint=true` dan `complaint=false`. | Keluhan berarti review dengan setidaknya satu aspek negatif; hasil pending/stale tidak diperlakukan sebagai bebas keluhan. | Shared review filters/API | Belum dijalankan |
| T-17 | FR-13 | Positif | Admin aktif/staff memasukkan kredensial valid. | Login berhasil dan diarahkan ke dashboard; session memakai mekanisme Django. | `apps/accounts/`, A4 login view | Belum dijalankan |
| T-18 | FR-13 | Positif/negatif | Logout melalui POST dengan CSRF, lalu akses halaman terlindungi. | Session berakhir; permintaan berikutnya kembali meminta autentikasi; GET logout tidak melakukan mutasi. | `apps/accounts/` | Belum dijalankan |
| T-19 | FR-13 | Negatif | Anon/nonstaff mencoba halaman atau API admin. | Halaman meminta login/menolak akses; API memakai 401/403 terstruktur, tidak membocorkan data admin. | `apps/accounts/`, admin APIs | Belum dijalankan |

## Uji nonfungsional yang direncanakan

| ID | NFR | Metode / data | Kriteria lulus | Modul/owner | Status |
|---|---|---|---|---|---|
| NT-01 | NFR-01 | Buat akun uji, inspeksi nilai password tersimpan, lalu validasi autentikasi dengan `check_password`. | Password plaintext tidak tersimpan; hash dapat diverifikasi oleh Django. Jangan mencetak kredensial. | A3 / accounts | Belum dijalankan |
| NT-02 | NFR-02 | Uji anon, user aktif nonstaff, dan staff pada route/API admin serta route publik. | Hak akses sesuai role; route mutasi admin tidak dapat dijalankan oleh anon/nonstaff. | A3, A5 / auth & APIs | Belum dijalankan |
| NT-03 | NFR-03 | Benchmark 1.000 ulasan pada hardware/environment yang dicatat; ukur preview/queue, inference, penyimpanan, render, serta end-to-end. | Total pemrosesan dan visualisasi tidak melebihi 3 detik seperti target sumber. Laporkan warm/cold, panjang teks, p95 per tahap dan hasil gagal apa adanya. | A5 / benchmark D2.3 | Belum dijalankan; jangan mengasumsikan async memenuhi target |
| NT-04 | NFR-04 | Gunakan predictor TEST yang ditahan dengan event; submit review sambil inference ditahan. | Request submit selesai dengan status pending tanpa menunggu predictor; worker memproses setelah commit. | A3, A5, A4 | Belum dijalankan |
| NT-05 | NFR-05 | Probe readiness tiap 60 detik pada deployment selama tujuh hari; simpan total probe dan outage. | Uptime minimal 99%; periode lebih singkat dilaporkan sebagai data parsial, bukan lulus 7 hari. | A5 / deployment | Belum dijalankan |
| NT-06 | NFR-06 | Upload skema salah/record invalid, termasuk file rusak; periksa respons dan DB. | Error jelas dan terstruktur; server tidak crash, data tidak diproses sebagian, raw row tidak masuk log. | A3, A4 / imports | Belum dijalankan |
| NT-07 | NFR-07 | Uji halaman pada viewport 360 px dan 1366 px; cek overflow, navigasi, form, chart dan keyboard. | Konten dapat digunakan pada kedua ukuran; tidak ada overflow horizontal yang menghalangi tugas. | A4 / UI | Belum dijalankan |
| NT-08 | NFR-08 | Review dashboard dengan keyboard/kontras dan walkthrough pengguna; periksa legenda, label, penyebut dan status empty/loading/error. | Informasi dapat dipahami; warna tidak menjadi satu-satunya pembeda dan nilai/penyebut dijelaskan. Kriteria final disetujui A4. | A4, A5 / UI analytics | Belum dijalankan |

## Skenario UAT

Skenario berikut adalah rencana awal Q2.1, bukan hasil UAT. Pada 11 Desember 2026, pengguna menyampaikan arahan dosen untuk memprioritaskan inti sains data; Q2.1 dikeluarkan dari scope aktif dan bukan syarat Gate G3. Tidak ada sesi, persetujuan, profil responden, atau jawaban aktual yang diklaim. Tabel dipertahankan sebagai jejak rencana awal.

| ID | Peran | Tugas yang dicoba | Kriteria penerimaan ringkas | Status |
|---|---|---|---|---|
| UAT-01 | Publik | Temukan info hotel, fasilitas, dan tipe kamar. | Informasi yang dicari dapat ditemukan dan dibaca. | Belum dilakukan |
| UAT-02 | Publik | Buka daftar ulasan dan bandingkan rating. | Ulasan/rating tampil dan dapat dipahami. | Belum dilakukan |
| UAT-03 | Publik | Kirim ulasan dengan rating dan teks. | Sistem mengonfirmasi penerimaan tanpa meminta login. | Belum dilakukan |
| UAT-04 | Admin | Login dengan akun admin valid. | Dashboard admin dapat diakses setelah login. | Belum dilakukan |
| UAT-05 | Admin | Kelola data hotel dan ulasan. | Perubahan yang sah tersimpan dan terlihat. | Belum dilakukan |
| UAT-06 | Admin | Impor file ulasan JSON/CSV yang valid. | Preview dan progres impor mudah dipahami; baris invalid tidak tersembunyi. | Belum dilakukan |
| UAT-07 | Admin | Baca ringkasan sentimen dan aspek. | Hasil, status analisis, dan batas cakupan mudah dipahami. | Belum dilakukan |
| UAT-08 | Admin | Gunakan operational insight untuk menemukan perhatian utama. | Ranking dan penyebut membantu interpretasi tanpa menganggap prediksi sebagai kebenaran. | Belum dilakukan |
| UAT-09 | Admin | Cari/filter ulasan. | Hasil sesuai kata kunci/filter yang dipilih. | Belum dilakukan |
| UAT-10 | Admin | Logout dan coba kembali membuka halaman terlindungi. | Sesi berakhir dan autentikasi diminta kembali. | Belum dilakukan |

### Prosedur historis bila scope UAT diaktifkan kembali

- Jalankan hanya setelah environment dan data aman untuk dicoba; sediakan akun admin uji dan data sintetis, bukan kredensial/data tamu produksi.
- Minta persetujuan responden terlebih dahulu. Responden publik mencoba UAT-01–03; responden dengan peran admin mencoba UAT-04–10. Sampaikan tujuan dan batas prediksi, tetapi jangan memandu jawaban atau menyelesaikan tugas untuk responden.
- Untuk setiap skenario catat tanggal, peran responden (anonim), persetujuan, berhasil/gagal/tidak dicoba, kendala yang diamati, dan umpan balik dengan kata-kata responden tanpa identitas sensitif. Catat jumlah responden yang benar-benar ikut; jangan menyebut sampel kecil representatif.
- Hanya jika UAT kembali masuk scope, simpan hasil aktual di `reports/testing/uat.md`. Jangan mengisi tabel dari test Selenium, tes otomatis, atau perkiraan anggota; jika belum ada responden, status tetap **belum dilakukan**.

## Oracle hitung manual untuk I2.1

Fixture sintetis ini dibuat khusus untuk test service analytics, bukan data hotel atau prediksi model. Tiga hasil bertanda `fixture-v1` adalah current/done; satu review pending dan satu review stale tidak menyumbang ke statistik aspek. Semua lima rating tetap menyumbang ke rata-rata/distribusi rating.

| Review | Rating | LOKASI | KEBERSIHAN | PELAYANAN | KAMAR_FASILITAS | HARGA | MAKANAN_MINUMAN | FASILITAS_PENDUKUNG | Status hasil |
|---|---:|---|---|---|---|---|---|---|---|
| R1 | 5 | POSITIF | POSITIF | NEGATIF | TIDAK_DISEBUT | POSITIF | NETRAL | TIDAK_DISEBUT | done/current |
| R2 | 3 | NEGATIF | POSITIF | TIDAK_DISEBUT | POSITIF | NETRAL | TIDAK_DISEBUT | NEGATIF | done/current |
| R3 | 1 | NEGATIF | TIDAK_DISEBUT | NEGATIF | NEGATIF | NEGATIF | NEGATIF | TIDAK_DISEBUT | done/current |
| R4 | 4 | — | — | — | — | — | — | — | pending |
| R5 | 2 | — | — | — | — | — | — | — | stale (hasil model lama dikecualikan) |

Expected output dari RULES bagian 7:

| Metrik | Nilai hitung manual |
|---|---|
| Total review `N`; current analyzed `C`; coverage | 5; 3; 3/5 = 60% |
| `analysis_counts` | done=3, pending=1, stale=1; total=5 |
| Rata-rata rating; distribusi rating | 15/5 = 3,0; rating 1, 2, 3, 4, 5 masing-masing 1 |
| LOKASI (P/G/U/T; mention `S`) | 1/2/0/0; 3 |
| KEBERSIHAN (P/G/U/T; S) | 2/0/0/1; 2 |
| PELAYANAN (P/G/U/T; S) | 0/2/0/1; 2 |
| KAMAR_FASILITAS (P/G/U/T; S) | 1/1/0/1; 2 |
| HARGA (P/G/U/T; S) | 1/1/1/0; 3 |
| MAKANAN_MINUMAN (P/G/U/T; S) | 0/1/1/1; 2 |
| FASILITAS_PENDUKUNG (P/G/U/T; S) | 0/1/0/2; 1 |
| Total kelas lintas aspek P/G/U/T; total mention | 5/8/2/6; 15; tujuh aspek × C = 21 target |
| Indeks kepuasan berbasis aspek | 100 × 5/15 = 33,3% |
| Review dengan setidaknya satu aspek negatif; tingkat keluhan | 3; 3/3 = 100% (penyebut C, bukan N) |
| Perlu perhatian segera | 1 review (R3: rating ≤2 dan ada aspek negatif) |
| Aspek paling banyak dibicarakan | LOKASI dan HARGA seri pada S=3; tie memakai urutan kanonik, LOKASI lebih dahulu |
| Aspek positif terbanyak | KEBERSIHAN, P=2 |
| Tingkat keluhan aspek tertinggi | PELAYANAN dan FASILITAS_PENDUKUNG seri pada G/S=100%; tie memakai urutan kanonik, PELAYANAN lebih dahulu |

`P/G/U/T` berturut-turut adalah POSITIF/NEGATIF/NETRAL/TIDAK_DISEBUT; `S=P+G+U`. Persentase polaritas memakai `S`, proporsi aspek disebut memakai `S/C`, dan TIDAK_DISEBUT bukan NETRAL. Fixture ini menjadi expected value untuk test I2.1, bukan hasil eksekusi atau klaim kualitas model.

Edge case penyebut nol untuk test yang sama: gunakan satu review current/done dengan tujuh polaritas TIDAK_DISEBUT. Untuk setiap aspek, P=G=U=0, T=1, S=0; semua persentase/indeks yang penyebutnya S harus `null` dan UI menampilkan “Belum ada data”, bukan 0%. Hitungan tetap integer 0.
