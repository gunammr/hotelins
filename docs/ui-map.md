# Peta UI HOTELINS (F3)

Pemilik: A4 Gek. Sumber route: RULES bagian 6. Mockup awal: `Tugas Kelompok 1/UI/` (referensi visual; penyelarasan keputusan ada di PLANNING bagian 3).

Dokumen ini mendaftar **14 halaman**, state wajib, dan catatan aksesibilitas fondasi. Implementasi halaman penuh: U1 (publik), U2 (admin pendukung), U3 (analitik), B2.2 (form hotel).

## Fondasi bersama (F3)

| Artefak | Path | Catatan |
|---|---|---|
| Base layout | `templates/base.html` | Nav publik, slot dashboard, skip link, CSRF form logout, banner DEMO |
| Design tokens | `static/css/tokens.css` | Warna brand/sentimen/status, tipografi, spacing; target 360 px / 1366 px |
| Vendor pin | `static/vendor/` + `MANIFEST.json` | Bootstrap 5.3.3, Chart.js 4.4.6; SHA-256 + lisensi MIT; **tanpa CDN** |
| Preview F3 | `static/preview/f3-base-preview.html` | Inspeksi 360/1366 sebelum F1; bukan halaman produksi |
| Chart hook | `{% block chart_js %}` di base | Halaman U3 memuat `chart.umd.min.js` lokal saat dibutuhkan |

Verifikasi layout sementara (tanpa Django/F1): buka `static/preview/f3-base-preview.html` di browser, uji lebar **360 px** dan **1366 px**. Setelah F1, verifikasi ulang lewat `{% static %}` pada `templates/base.html`. Angka scaffold berlabel **DEMO**.

## Empat belas halaman

| # | Route | Nama UI | Peran | Task | Template target |
|---|---|---|---|---|---|
| 1 | `/` | Beranda | Publik | U1 | `templates/public/home.html` |
| 2 | `/hotel/` | Tentang | Publik | U1 | `templates/public/hotel.html` |
| 3 | `/rooms/` | Jenis Kamar | Publik | U1 | `templates/public/rooms.html` |
| 4 | `/reviews/` | Ulasan | Publik | U1 | `templates/public/review_list.html` |
| 5 | `/reviews/new/` | Berikan Ulasan | Publik | U1 | `templates/public/review_form.html` |
| 6 | `/accounts/login/` | Masuk admin | Publik → admin | U2 | `templates/accounts/login.html` |
| 7 | `/dashboard/` | Dashboard | Admin | U3 | `templates/dashboard/analytics/home.html` |
| 8 | `/dashboard/hotel/` | Kelola hotel | Admin | B2.2 | `templates/dashboard/hotel.html` |
| 9 | `/dashboard/reviews/` | Manajemen ulasan | Admin | U2 | `templates/dashboard/reviews/list.html` |
| 10 | `/dashboard/reviews/<uuid>/` | Detail ulasan | Admin | U2 | `templates/dashboard/reviews/detail.html` |
| 11 | `/dashboard/sentiment/` | Analisis Sentimen | Admin | U3 | `templates/dashboard/analytics/sentiment.html` |
| 12 | `/dashboard/aspects/` | Analisis Aspek | Admin | U3 | `templates/dashboard/analytics/aspects.html` |
| 13 | `/dashboard/complaints/` | Indikasi Keluhan | Admin | U3 | `templates/dashboard/analytics/complaints.html` |
| 14 | `/dashboard/imports/` | Impor ulasan | Admin | U2 | `templates/dashboard/imports/index.html` |

Logout hanya `POST /accounts/logout/` (bukan halaman GET). `/admin/` Django bukan bagian 14 halaman produk.

## State wajib per jenis halaman

### Publik (1–5)

| State | Kapan | Perilaku UI |
|---|---|---|
| Loading | Fetch daftar/filter ulasan | Skeleton atau `.hi-loading`; jangan kosongkan tanpa umpan balik |
| Empty | Tidak ada ulasan / filter kosong | `.hi-empty` + ajakan beri ulasan bila relevan |
| Error | API/server gagal | `.hi-error` + pesan singkat; tanpa stack trace |
| Validation | Form berikan ulasan | Label terhubung input; error field dari server; tombol disable selama request |
| Success | Submit 201 | Konfirmasi; status analisis `pending` (tidak menunggu model) |
| Demo | Fixture sebelum DB siap | Banner DEMO; angka berlabel demo |

Filter publik mengikuti RULES: `q`, `rating`, `aspect`, `polarity`, `complaint`, `date_from`, `date_to`, `page`.

### Login (6)

| State | Perilaku |
|---|---|
| Default | Form username + password; label terhubung; tidak ada registrasi publik |
| Validation | Kredensial invalid — pesan generik |
| Forbidden | User non-staff diarahkan / ditolak sesuai B1 |
| Success | Redirect ke `/dashboard/` |

Teks mockup “daftar” diganti petunjuk hubungi administrator (PLANNING bagian 3).

### Dashboard analitik (7, 11–13)

| State | Perilaku |
|---|---|
| Loading | Chart/area ringkasan menampilkan `.hi-loading` |
| Empty / Belum ada data | Persentase `null` → teks `Belum ada data` (bukan 0% palsu) |
| Partial coverage | Tampilkan coverage C/N dan `analysis_counts` |
| Error | Gagal endpoint analytics |
| Demo (U3.1) | Fixture JSON berlabel DEMO; nonaktif di mode final (U3.2) |
| Filter aktif | Jelaskan filter di UI; satuan penyebut sesuai RULES bagian 7 |

Label polaritas: POSITIF / NEGATIF / NETRAL; `TIDAK_DISEBUT` terpisah, bukan netral. Tidak ada `overall_sentiment` model.

### Manajemen ulasan & detail (9–10)

| State | Perilaku |
|---|---|
| pending / processing / done / failed / stale | Badge status; failed menampilkan `analysis_error_code` tanpa stack |
| Retry | Tombol hanya admin; memanggil API retry A5 |
| Empty list | Tidak ada hasil filter |
| Conflict 409 | Edit versi usang — minta muat ulang |
| Tujuh aspek | Selalu tampil lengkap termasuk TIDAK_DISEBUT |

### Impor (14)

| State | Perilaku |
|---|---|
| Upload | Pilih CSV/JSON/JSONL; batas ukuran dari RULES |
| Preview | Ringkasan accepted/duplicate/invalid + error baris; `commit_token` |
| Progress | `analysis_counts` batch setelah commit |
| Error | File rusak / hotel mismatch / terlalu besar |
| Export | Unduh hasil sesuai filter (CSV/JSON) |

### Kelola hotel (8)

| State | Perilaku |
|---|---|
| Form default | Profil, fasilitas, jenis kamar, galeri asset key (allowlist) |
| Validation | Error field server-side |
| Success | Perubahan terlihat di halaman publik Tentang/Kamar |
| Empty gallery | Placeholder aset; tanpa upload publik di luar scope |

Implementasi B2.2 (2026-11-30): route `hotels:dashboard_hotel` → `templates/dashboard/hotel.html`; form di `apps/hotels/forms.py`; sidebar bersama `templates/dashboard/_admin_sidebar.html`. Galeri hanya dari `HOTEL_IMAGE_ASSET_SOURCES` (A3).

## Navigasi

**Publik:** Beranda · Tentang · Jenis Kamar · Ulasan · Berikan Ulasan · Masuk admin

**Admin (setelah login staff):** Dashboard · Kelola hotel · Ulasan · Sentimen · Aspek · Keluhan · Impor · Keluar (POST)

Slot `{% block dashboard_nav %}` di `base.html` diisi pada U2/U3.

## Aksesibilitas fondasi (DoD F3)

| Pemeriksaan | Status F3 | Catatan |
|---|---|---|
| Skip link ke `#main` | Ada di `base.html` | Fokus keyboard |
| Heading berurutan di scaffold | Ada (`h1`) | Halaman anak wajib lanjutkan hierarki |
| Label form terhubung `for`/`id` | Ada di scaffold form + login | U1–U2 wajib sama |
| Tombol untuk aksi, link untuk navigasi | Ada | Logout = button POST |
| Fokus terlihat | `tokens.css` `:focus-visible` | Jangan hilangkan outline |
| 360 px | Token + navbar collapse Bootstrap | Uji visual + keyboard: lihat `docs/a4-f3-keyboard-checklist.md` |
| 1366 px | Container `container-xl` / max-width token | Uji visual + keyboard: lihat `docs/a4-f3-keyboard-checklist.md` |
| Angka demo berlabel | Banner + teks DEMO | Wajib sampai data operasional |
| Uji keyboard manual | Checklist F3 + bukti Q2.2 mesin | Lihat `docs/a4-f3-keyboard-checklist.md` dan `reports/testing/usability.md` |
| Q2.2 usability (360/1366) | Progres `[~]` (belum DoD penuh) | `reports/testing/usability.md`; JSON publik+admin; screenshot `reports/testing/q22-screenshots/`; lanjut: `docs/a4-q22-next-steps.md` |

## Dependensi lintas anggota

| Butuh dari | Untuk |
|---|---|
| A3 F1 | `STATICFILES`, `{% static %}`, wiring template dirs |
| A3 B1.1 / B2.1 | Data nyata halaman publik (sebelum itu: fixture berlabel) |
| A3 B1.2 / B3 | API admin + impor untuk U2 |
| A5 I2.2 | Endpoint analytics untuk U3.2 |
| A4 saja | Jangan ubah label/polaritas di browser; validasi bisnis tetap di server |

## Out of scope F3

- Halaman U1/U2/U3 penuh (filter, Chart.js, submit Idempotency-Key, CRUD admin)
- `charts.js` penuh dan endpoint analytics nyata (U3.2 / I2.2)
- Mengubah models, API, Compose, atau `ml/`

Catatan 2026-11-30: U1/U3.1/F3 masuk `main` (G1). B2.2: dashboard kelola hotel aktif di sidebar; uji `tests.test_b2_2_hotel_dashboard`.

Selaras visual 2026-11-30: acuan `docs/rtm/ui-design` (Figma Make) → token/nav/footer/login/admin shell; rincian `docs/a4-figma-ui-align.md`. Folder React referensi tidak digabung ke runtime Django.

## Panduan membaca kode (presentasi A4)

Semua file sumber F3 sudah diberi komentar berbahasa Indonesia. File vendor minified (`bootstrap.min.*`, `chart.umd.min.js`) **tidak** dikomentari baris-per-baris karena milik upstream; peraninya dijelaskan di `MANIFEST.json`.

| File | Apa yang dijelaskan di komentar | Poin bicara singkat |
|---|---|---|
| `templates/base.html` | Setiap block Django, nav 14-route, CSRF logout, banner DEMO, scaffold state & form | “Ini kerangka semua halaman; anak cukup `extends` dan isi `content`.” |
| `static/css/tokens.css` | Arti tiap variabel `--hi-*`, badge polaritas, state UI, media query 360/1366 | “Satu sumber warna/status agar UI konsisten dan TIDAK_DISEBUT ≠ NETRAL.” |
| `static/vendor/MANIFEST.json` | Field `description` / `sha256_note` per paket & file | “Vendor dipin + di-hash; demo tidak bergantung CDN.” |
| `static/preview/f3-base-preview.html` | Mirror layout tanpa Django untuk demo visual | “Buka di browser, set 360 & 1366 px untuk bukti DoD sementara.” |
| `docs/ui-map.md` (dokumen ini) | Kontrak 14 halaman + state | “Peta pekerjaan U1–U3 agar tidak bentrok dengan A3/A5.” |

Urutan demo disarankan: (1) buka preview → (2) tunjukkan tokens/badge → (3) buka `base.html` (block & CSRF) → (4) buka `MANIFEST.json` (pin versi) → (5) tunjuk tabel 14 halaman di ui-map.
