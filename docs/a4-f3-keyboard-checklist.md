# Checklist uji keyboard F3 (A4 Gek)

Tanggal penyusunan: 2026-11-29  
Tanggal uji keyboard: 2026-11-30  
Pemilik: A4 Gek  
Status: **uji keyboard + overflow 360/1366 lulus** (bukti otomatis Selenium/Chrome atas instruksi A4).

Dokumen ini memisahkan (1) pemeriksaan kode, dan (2) uji keyboard. Bukti mesin: `reports/testing/a4-ui-evidence.json` (ringkasan `all_pass: true`).

## 1) Bukti inspeksi kode

Perintah:

```bash
docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py check
docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py test tests.test_ui_foundation tests.test_u1_u3_pages
```

| Pemeriksaan | Hasil | Bukti |
|---|---|---|
| Skip link ke `#main` | Ada | `templates/base.html` |
| Target `id="main"` | Ada | `<main id="main">` |
| Label form login | Ada | `id_username`, `id_password` |
| Label form ulasan | Ada | `id_guest_name`, `id_text` + star picker |
| Logout POST + CSRF | Ada | form logout |
| Fokus terlihat | Ada | `:focus-visible` + outline terukur di uji |
| Tanpa CDN | Ada | vendor lokal |
| Guard overflow | Ada | `overflow-x: clip` + uji 360/1366 |

## 2) Uji keyboard & viewport (2026-11-30)

Perintah bukti:

```bash
.venv/bin/python scripts/a4_ui_evidence.py http://127.0.0.1:8000 reports/testing/a4-ui-evidence.json
```

Hasil ringkas: `overflow_360_1366_ok`, `skip_link_ok`, `no_focus_trap_ok`, `focus_outline_seen`, `login_tab_order_ok`, `review_form_tab_order_ok` → **semua true**.

Halaman diuji: `/`, `/hotel/`, `/rooms/`, `/reviews/`, `/reviews/new/`, `/accounts/login/` pada lebar **360** dan **1366**.

| Langkah | 360 px | 1366 px | Catatan / lulus? |
|---|---|---|---|
| Tab pertama fokus ke skip link | [x] | [x] | Lulus semua halaman uji |
| Enter pada skip link pindah ke `#main` | [x] | [x] | Lulus |
| Tab melewati brand + menu tanpa jebakan fokus | [x] | [x] | Tidak ada fokus terjebak |
| Outline fokus terlihat di link/tombol/input | [x] | [x] | Terdeteksi pada uji |
| Form login: Tab username → password | [x] | [x] | Urutan `id_username` sebelum `id_password` |
| Form ulasan: Tab guest_name → text | [x] | [x] | Star picker di antara; urutan nama→teks lulus |
| Tidak ada scrollbar horizontal | [x] | [x] | `overflow_x_px = 0` |

## 3) Batas klaim

- Bukti ini menutup DoD keyboard/overflow F3 dari sisi A4 dengan artefak JSON.
- Review formal A3 tetap diperlukan sebelum F3 dicentang di PLANNING.
- Angka ilustratif di UI tanpa prefix teks “DEMO” sesuai keputusan tampilan A4 2026-11-30; fixture chart tetap di `HotelinsCharts.DEMO_SUMMARY` (kode).
