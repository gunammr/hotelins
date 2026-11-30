# Selaras UI Django ↔ `docs/rtm/ui-design` (A4)

Tanggal: 2026-11-30  
Pemilik: A4 Gek  
Branch: `feature/A4-figma-ui-align`

## Pemetaan

| Referensi Figma Make | Target Django (tidak mengubah backend) |
|---|---|
| `src/index.css` (navy/gold/cream) | `static/css/tokens.css` |
| `src/components/Header.tsx` | `templates/base.html` + nav di `tokens.css` |
| `src/components/Footer.tsx` | `templates/base.html` footer kolom |
| `src/pages/*` | `templates/public/*` + `static/css/public.css` (warna/CTA) |
| `src/admin/AdminLogin.tsx` | `templates/accounts/login.html` + `login.css` |
| `src/admin/AdminLayout.tsx` | `templates/dashboard/_admin_sidebar.html` + `dashboard.css` |
| `AdminRegister.tsx` | **Tidak diadopsi** (registrasi publik di luar scope RULES) |

## Yang diadopsi

- Palet navy `#0F2044`, gold `#C9A96E`, cream `#F8F6F2`
- Brand mark “H” + subtitle Premium Hotel
- Nav aktif navy; CTA “Berikan Ulasan” gold
- Login outline; copy panel kiri mendekati AdminLogin
- Sidebar admin: label Informasi Hotel / Upload Data; active gold tint
- Footer multi-kolom (brand / navigasi / kontak)
- Beranda: hero full-bleed, strip sorotan, about, fasilitas 6 kartu, preview kamar, band ulasan (`HomePage.tsx`)
- Hotel/Kamar/Ulasan/Form: page-hero navy + section cream/putih seperti Figma
- Tanpa CDN Unsplash — panel visual lokal/CSS (aset galeri tetap allowlist A3)

## Yang tidak diubah (milik rekan / kontrak)

- URL, views bisnis, models, API, worker, migrasi
- Auth tetap username/password staff (bukan email mockup)
- Tidak menyalin React/JSX atau CDN Unsplash sebagai aset wajib
- Font tetap stack sistem offline (tanpa Google Fonts CDN)

## Cek manual browser

1. `/` `/hotel/` `/rooms/` `/reviews/` `/reviews/new/` — nav + footer + gold CTA  
2. `/accounts/login/` — split navy/gold; submit tetap Django  
3. `/dashboard/` dan `/dashboard/hotel/` (staff) — sidebar gold active  
4. Lebar **360px** dan **1366px** — tanpa overflow horizontal

## Depth / anti-flat (2026-11-30)

Ditambah layer atmosfer (orb, grain, vignette), bayangan kartu, hover lift, dan highlight gold tanpa CDN gambar.
