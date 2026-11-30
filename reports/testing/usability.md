# Q2.2 — Uji usability / responsif / keyboard (A4 Gek)

Tanggal: 2026-12-01 (Asia/Makassar)  
Branch: `feature/Q2.2-usability-responsive`  
Pemilik: A4 Gek · Reviewer: A1  
Status dokumen: **progres Q2.2 (belum DoD penuh)** — jangan centang `[x]` di PLANNING sebelum review A1 + klaim sisa terpenuhi.

## Ruang lingkup

Sesuai PLANNING Q2.2 dan catatan early-start Sprint 3:

- Uji layout **360 px** dan **1366 px**
- Uji **keyboard** (skip link, Tab, fokus terlihat, tanpa jebakan fokus)
- Catat temuan usability UI; perbaiki hanya path A4 (`templates/`, `static/css/`, `static/js` milik UI)
- **Tidak** mengubah API/validasi bisnis milik A3/A5
- Verifikasi `model_version` hasil model nyata di detail admin: **belum dilakukan**; worker lokal kini ready, tetapi bundle hanya tersedia pada service worker

UAT responden manusia (UAT-01–10) adalah **Q2.1 (A1)**; dokumen ini bukan pengganti UAT.

Pembaruan environment 2026-12-01: `check_worker` melaporkan ready dan `/health/ready/` merespons HTTP 200. Compose memasang bundle hanya pada worker; opt-in real-model test dari service web tidak dapat memuat bundle (`model_missing`) dan bukan bukti model rusak. Tampilan `model_version` nyata pada detail admin tetap belum diverifikasi.

## Bukti otomatis (publik + login form)

```bash
.venv/bin/python scripts/a4_ui_evidence.py http://127.0.0.1:8000 reports/testing/q22-ui-evidence.json
```

| Pemeriksaan | Hasil |
|---|---|
| Overflow 360 / 1366 | lulus |
| Skip link Tab → Enter ke `#main` | lulus |
| Tidak ada jebakan fokus | lulus |
| Outline fokus terlihat | lulus |
| Urutan Tab login | lulus |
| Urutan Tab form ulasan | lulus |
| `all_pass` | **true** |

## Bukti admin shell (setelah login staff)

```bash
.venv/bin/python scripts/q22_admin_ui_evidence.py \
  http://127.0.0.1:8000 \
  reports/testing/q22-admin-ui-evidence.json \
  reports/testing/q22-screenshots
```

Ringkas (`q22-admin-ui-evidence.json`, 2026-12-01):

| Pemeriksaan | Hasil |
|---|---|
| Overflow admin 360 / 1366 | lulus |
| `.hi-admin-shell` pada 7 halaman admin | lulus |
| 7 tautan sidebar aktif (bukan disabled) | lulus |
| Tombol logout POST di sidebar | lulus |
| Screenshot PNG | 14 + 2 detail = **16** di `reports/testing/q22-screenshots/` |
| `all_pass` | **true** |

Halaman: `/dashboard/`, `/dashboard/hotel/`, `/dashboard/reviews/`, `/dashboard/sentiment/`, `/dashboard/aspects/`, `/dashboard/complaints/`, `/dashboard/imports/` pada 360 & 1366.  
Detail ulasan: `/dashboard/reviews/<uuid>/` dicek terpisah (ada `#review-guest`, `#review-retry`, `#review-delete`; screenshot `dashboard_reviews_detail_360.png` / `_1366.png`).

Akun uji lokal sementara: `q22-a4` (staff). Bukan kredensial produksi.

## Temuan + perbaikan A4

| ID | Temuan | Perbaikan | Status |
|---|---|---|---|
| U-01 | Sidebar menonaktifkan menu U2/U3.2 | Aktifkan route nyata di `_admin_sidebar.html` | Diperbaiki |
| U-02 | Ulasan/impor/analitik data tanpa shell admin | Selaraskan ke `hi-admin-shell`; ID/`data-*` JS API dipertahankan | Diperbaiki |
| U-03 | `model_version` hasil worker nyata | Worker ready; tampilan detail admin belum diperiksa | Belum selesai |

## Checklist operator (terisi dari bukti mesin + screenshot)

| Langkah | 360 | 1366 | Catatan |
|---|---|---|---|
| Sidebar: semua item menu dapat diklik | [x] | [x] | `sidebar_links_enabled_ok` |
| `/dashboard/reviews/` filter + tabel (`table-responsive`) | [x] | [x] | screenshot + overflow 0 |
| `/dashboard/reviews/<uuid>/` label form + Simpan/Retry/Hapus | [x] | [x] | elemen ID ada; screenshot detail |
| `/dashboard/imports/` label input file | [x] | [x] | screenshot imports |
| Tab keyboard publik/login | [x] | [x] | `q22-ui-evidence.json` |
| Logout POST dari sidebar | [x] | [x] | `logout_present_ok` |

## Tahapan lanjut A4 (penutupan Q2.2 dan bukti G3)

1. **Closing Q2.2:** minta review A1; baru centang PLANNING setelah review selesai dan perubahan sudah masuk branch integrasi aktif.
2. **Verifikasi model nyata:** worker sudah ready; submit ulasan sintetis melalui aplikasi lokal, tunggu job selesai, lalu buka detail ulasan admin dan catat `model_version=indobert-m23` serta tujuh aspek. Ambil screenshot; isu backend → A5/A3, isu tampilan → A4. Jangan menjalankan smoke model dari service web karena bundle tidak dipasang di sana.
3. **Sprint 4 artikel (AC1.2 A4):** Methodology (mockup/UI + alur pengguna), Results (usability), Conclusion and Further Works — tulis sendiri, jangan generate naskah final tanpa dasar.  
4. **Jangan** mengambil perbaikan validasi bisnis, worker, atau API analytics milik rekan.

## Batas klaim

- Bukti mesin publik + admin shell **lulus**; perbaikan navigasi **dilakukan**.  
- Q2.2 di PLANNING tetap **tidak `[x]`** sampai review A1; status wajar: **`[~]` progres**.  
- UAT responden = Q2.1.  
- Bukti model nyata di service worker tersedia (`check_worker` ready); klaim model/version pada UI admin tetap menunggu verifikasi detail dan review A1.
