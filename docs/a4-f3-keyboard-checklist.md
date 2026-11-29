# Checklist uji keyboard F3 (A4 Gek)

Tanggal penyusunan: 2026-11-29  
Pemilik: A4 Gek  
Status: **bukti kode tersedia; uji keyboard manual browser masih harus dijalankan anggota A4**.

Dokumen ini memisahkan (1) pemeriksaan kode otomatis/inspeksi, dan (2) uji keyboard manual yang wajib dilakukan manusia. Jangan mencentang DoD F3 hanya dari bagian (1).

## 1) Bukti inspeksi kode (sudah dicek)

Perintah:

```bash
cd /Users/widiaksaputra/hotelins
source .venv/bin/activate
python manage.py check
python manage.py test tests.test_ui_foundation
```

Hasil inspeksi render/template (2026-11-29):

| Pemeriksaan | Hasil | Bukti |
|---|---|---|
| Skip link ke `#main` | Ada | `templates/base.html` teks “Lewati ke konten utama” |
| Target `id="main"` | Ada | `<main id="main" ...>` |
| Label form login `for`/`id` | Ada | `id_username`, `id_password` pada `templates/accounts/login.html` |
| Label form scaffold | Ada | `id_guest_name`, `id_rating`, `id_text` pada `base.html` |
| Logout POST + CSRF | Ada | form `method="post"` ke `accounts:logout` |
| Fokus terlihat | Ada | `static/css/tokens.css` aturan `:focus-visible` |
| Tanpa CDN | Ada | vendor lokal Bootstrap/Chart.js |
| Guard overflow 360/1366 | Ada | `overflow-x: clip` pada `tokens.css` |
| Angka DEMO berlabel | Ada | banner/teks DEMO di scaffold |

## 2) Uji keyboard manual (wajib A4, belum diklaim selesai)

Siapkan:

```bash
# opsi A: preview statis (tanpa DB)
open static/preview/f3-base-preview.html

# opsi B: Django (butuh Postgres/Docker)
source .venv/bin/activate
python manage.py runserver
# lalu buka http://127.0.0.1:8000/accounts/login/
```

Isi hasil nyata (centang setelah dicoba sendiri):

| Langkah | 360 px | 1366 px | Catatan / lulus? |
|---|---|---|---|
| Tab pertama fokus ke skip link | [ ] | [ ] | |
| Enter pada skip link pindah ke `#main` | [ ] | [ ] | |
| Tab melewati brand + menu tanpa jebakan fokus | [ ] | [ ] | |
| Outline fokus terlihat di link/tombol/input | [ ] | [ ] | |
| Form login: label terbaca, Tab berurutan username → password → Masuk | [ ] | [ ] | |
| Tidak ada scrollbar horizontal | [ ] | [ ] | |

Setelah diisi, lampirkan screenshot singkat (opsional) dan update baris kontribusi di `docs/contributions.md`.

## 3) Batas klaim

- Inspeksi kode **bukan** pengganti uji keyboard manual.
- F3 / G0 **jangan dicentang** sampai baris bagian 2 terisi oleh A4.
