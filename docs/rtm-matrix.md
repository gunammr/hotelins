# Matriks kebutuhan HOTELINS

Status: pemetaan Q1.1 dari 29 November 2026. Kolom status kebutuhan di bawah adalah snapshot rancangan saat itu, bukan hasil pengujian terbaru. Hasil awal Q1.2 pada Sprint 2 ada di [`reports/testing/fr-execution.md`](../reports/testing/fr-execution.md).

## Sumber dan keputusan traceability

- Dokumen sumber proyek: `docs/rtm/2408561_Kelompok 3_HOTEL MANAGEMENT AND GUEST REVIEW ANALYTICS SYSTEM (1).pdf`, §3.4.1–3.4.2 (hlm. 34–36), §3.9 (hlm. 61–67). Deskripsi kebutuhan diringkas, bukan diklaim sebagai hasil implementasi.
- PDF sumber tersedia di `docs/rtm/` untuk memeriksa kutipan halaman.
- Rute dan kontrak aplikasi: [`RULES.md`](../RULES.md), terutama bagian 3, 5–7; rute halaman juga dipetakan pada [`docs/ui-map.md`](./ui-map.md).
- Sprint, pemilik, dependensi, target NFR, dan DoD: [`PLANNING.md`](../PLANNING.md), bagian 3, 6–7.

**Status kode:** Rute produk sudah bertambah pada branch integrasi Sprint 1–2. Pemetaan berikut tetap menunjukkan target per FR; status aktual tiap kasus harus dibaca pada laporan Q1.2 dan diverifikasi ulang ketika integrasi selesai.

**Ketidaksesuaian sumber:** §3.4.2 mendefinisikan NFR-06 sebagai penanganan upload berskema salah, NFR-07 sebagai responsivitas desktop/seluler, dan NFR-08 sebagai kejelasan visualisasi/warna. Tabel pengujian §3.9.2 tampak menggeser label NFR-06–08. Matriks ini mengikuti definisi kebutuhan §3.4.2 dan mencatat ketidaksesuaian untuk konfirmasi A4/tim; PDF sumber tidak diubah. Target NFR-03 tetap 1.000 ulasan dalam maksimal 3 detik; pengukuran tiap tahap dan end-to-end mengikuti PLANNING, bukan penggantian target.

## Kebutuhan fungsional

| ID | Kebutuhan ringkas | Rute / modul target | Pemilik yang perlu menyetujui | Kasus | Status |
|---|---|---|---|---|---|
| FR-01 | Tamu melihat informasi hotel, fasilitas, dan tipe kamar. | `GET /`, `/hotel/`, `/rooms/`; `apps/hotels/`, template publik | A3, A4 | T-01 | Draf; belum diimplementasi/diuji |
| FR-02 | Tamu melihat ulasan publik beserta rating. | `GET /reviews/`, `GET /api/v1/reviews/`; `apps/reviews/` | A3, A4 | T-02 | Draf; belum diimplementasi/diuji |
| FR-03 | Tamu tanpa login mengirim rating 1–5 dan teks ulasan. | `/reviews/new/`, `POST /api/v1/reviews/`; `apps/reviews/`, `apps/analysis/services.py::enqueue_review` | A3, A4, A5 | T-03, T-04 | Draf; belum diimplementasi/diuji |
| FR-04 | Admin mengimpor ulasan dari JSON atau CSV. Kontrak proyek juga menerima JSONL. | `/dashboard/imports/`, `/api/v1/admin/imports/preview/` dan `/commit/`; `apps/reviews/imports.py` | A3, A4 | T-05, T-06 | Draf; belum diimplementasi/diuji |
| FR-05 | Admin melakukan CRUD ulasan dan informasi hotel. | `/dashboard/reviews/`, `/dashboard/reviews/<uuid>/`, `/dashboard/hotel/`; `apps/reviews/`, `apps/hotels/` | A3, A4 | T-07 | Draf; belum diimplementasi/diuji |
| FR-06 | Teks ulasan diproses untuk membersihkan karakter/noise sesuai konfigurasi preprocessing. Teks sumber yang tersimpan tetap asli. | Pipeline `ml/preprocessing.py`; hasil dipakai oleh model, bukan route tulis | A2, A3 | T-08 | Draf; detail transformasi menunggu konfigurasi A2 |
| FR-07 | Pipeline teks mendukung case folding, tokenisasi, segmentasi kalimat, dan stopword removal untuk bahasa Indonesia. | `ml/preprocessing.py`, `ml/train_baseline.py` | A2 | T-09 | Draf; belum diimplementasi/diuji |
| FR-08 | Analisis mengeluarkan tujuh aspek kanonik. | `ml/inference.py`; `apps/analysis/jobs.py`; schema hasil `apps/analysis/` | A2, A3, A5 | T-10 | Draf; kontrak tujuh aspek di RULES |
| FR-09 | Tiap aspek mendapat satu polaritas POSITIF, NEGATIF, NETRAL, atau TIDAK_DISEBUT. | `ml/schema.py`, `ml/inference.py`; `apps/analysis/` | A2, A3, A5 | T-11 | Draf; belum ada evaluasi kualitas model |
| FR-10 | Admin melihat ringkasan, grafik aspek/sentimen, rating rata-rata, dan kepuasan. | `/dashboard/`, `/dashboard/sentiment/`; `/api/v1/admin/analytics/summary/`; `apps/analytics/` | A4, A5 | T-12 | Draf; rumus wajib mengikuti RULES bagian 7 |
| FR-11 | Dashboard menunjukkan aspek terbanyak dibicarakan, positif terbanyak, dan keluhan tertinggi. | `/dashboard/`, `/dashboard/aspects/`, `/dashboard/complaints/`; analytics service | A4, A5 | T-13 | Draf; rumus wajib mengikuti RULES bagian 7 |
| FR-12 | Admin mencari dan memfilter ulasan menurut rating, keluhan, aspek, dan polaritas. | `/dashboard/reviews/`, `GET /api/v1/admin/reviews/`; `apps/reviews/filters.py` | A3, A4 | T-14, T-15, T-16 | Draf; kombinasi aspek/polaritas harus cocok pada aspek yang sama |
| FR-13 | Admin login/logout; pengguna tanpa hak tidak dapat mengakses fungsi admin. | `/accounts/login/`, `POST /accounts/logout/`, `/dashboard/`, `/api/v1/admin/`; `apps/accounts/` | A3, A4 | T-17, T-18, T-19 | Draf; belum diimplementasi/diuji |

## Kebutuhan nonfungsional

| ID | Kriteria sumber | Modul / rute target | Pemilik | Test plan | Status bukti |
|---|---|---|---|---|---|
| NFR-01 | Password admin di-hash sebelum disimpan, tidak tersimpan plaintext. | `apps/accounts/`, Django auth/ORM | A3 | NT-01 | Belum diuji |
| NFR-02 | Hak akses membatasi proses analisis dan manipulasi data sesuai role. | `apps/accounts/`, `apps/reviews/`, `apps/analysis/`, `/api/v1/admin/` | A3, A5 | NT-02 | Belum diuji |
| NFR-03 | Pemrosesan dan visualisasi analisis untuk 1.000 ulasan tidak melebihi 3 detik. | Import, worker, analytics, halaman dashboard; benchmark D2.3 | A5; A3 untuk request/write | NT-03 | Belum diukur; target tidak diubah |
| NFR-04 | Ekstraksi aspek berjalan asinkron agar UI tetap responsif. | `enqueue_review`, `apps/analysis/jobs.py`, worker, submit UI | A3, A4, A5 | NT-04 | Belum diuji |
| NFR-05 | Uptime minimal 99%. | Runtime/deployment, readiness dan probe | A5 | NT-05 | Belum diukur; periode 7 hari/interval 60 detik sesuai PLANNING |
| NFR-06 | Upload dengan skema tidak sesuai ditangani dengan error yang jelas, bukan crash atau partial write. | `/api/v1/admin/imports/preview/`, `apps/reviews/imports.py`, UI impor | A3, A4 | NT-06 | Belum diuji |
| NFR-07 | Antarmuka responsif pada desktop dan seluler. | 14 halaman pada `docs/ui-map.md`; `templates/`, `static/` | A4 | NT-07 | Belum diuji; target viewport 360 px dan 1366 px |
| NFR-08 | Visualisasi intuitif dan indikator warna dapat dibedakan. | Dashboard analytics dan design tokens | A4, A5 | NT-08 | Belum diuji; perlu inspeksi aksesibilitas/usability |

## Review pemilik

| Area | Pemilik/reviewer yang diminta | Status |
|---|---|---|
| Auth, ulasan, hotel, validasi dan filter (A3) | A3 | Menunggu konfirmasi scope/route |
| Template, route halaman, responsivitas dan warna (A4) | A4 (reviewer Q1.1) | Menunggu review draf dan ketidaksesuaian label NFR sumber |
| Preprocessing dan kontrak model (A2) | A2 | Menunggu konfirmasi FR-06–09 dan test oracle |
| Worker dan analytics (A5) | A5 | Menunggu konfirmasi NFR-03/04 dan fixture I2.1 |

Persetujuan pemilik adalah bagian DoD Q1.1. Tidak ada persetujuan yang diasumsikan dari dokumen ini.
