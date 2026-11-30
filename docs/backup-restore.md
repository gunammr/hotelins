# D2.2 — Panduan Backup dan Restore PostgreSQL

> **Pemilik:** A3 (Udhena) | **Sprint 3** | Diuji: 2026-12-01

---

## Prasyarat

- Docker Desktop berjalan
- Stack HOTELINS aktif: `docker compose -f compose.yaml -f compose.dev.yaml up -d`
- Variabel DB (dari `.env`): `POSTGRES_DB=hotelins`, `POSTGRES_USER=hotelins`

> **Peringatan:** Jangan jalankan restore ke database development (`hotelins`) yang berisi data nyata tanpa backup terlebih dahulu. Restore ke `hotelins` akan menimpa seluruh data yang ada.

---

## 1. Backup — `pg_dump`

Jalankan dari direktori root proyek (di luar container):

```powershell
# Windows PowerShell — jalankan dari direktori root proyek
docker compose -f compose.yaml -f compose.dev.yaml exec -T db `
  pg_dump -U hotelins -d hotelins --no-password `
  > backup_$(Get-Date -Format "yyyyMMdd_HHmm").sql
```

**Atau di Linux/macOS:**

```bash
docker compose -f compose.yaml -f compose.dev.yaml exec -T db \
  pg_dump -U hotelins -d hotelins --no-password \
  > backup_$(date +%Y%m%d_%H%M).sql
```

### Output yang dihasilkan

```
-- PostgreSQL database dump
-- Dumped from database version 17.12 (Debian 17.12-1.pgdg13+1)
-- Dumped by pg_dump version 17.12 (Debian 17.12-1.pgdg13+1)
...
(diikuti DDL CREATE TABLE dan INSERT untuk semua tabel)
```

Ukuran file (data dev, 2 review): ~107 KB. Ukuran akan bertumbuh sesuai volume data.

### Verifikasi file backup

```powershell
Get-Item backup_*.sql | Select-Object Name, Length
```

---

## 2. Restore ke Database Uji (Disposable)

> Gunakan database uji terpisah — **jangan** restore ke `hotelins` dev yang berisi data.

### Langkah 1 — Buat database uji

```powershell
docker compose -f compose.yaml -f compose.dev.yaml exec -T db `
  createdb -U hotelins hotelins_restore_test
```

### Langkah 2 — Restore backup

```powershell
Get-Content backup_<tanggal>.sql | `
  docker compose -f compose.yaml -f compose.dev.yaml exec -T db `
  psql -U hotelins -d hotelins_restore_test
```

**Output akhir restore (normal):**

```
ALTER TABLE
ALTER TABLE
ALTER TABLE
...
(setiap tabel diselesaikan)
restore exit: 0
```

### Langkah 3 — Verifikasi jumlah tabel dan row

```powershell
# Jumlah tabel publik (harus 20)
docker compose -f compose.yaml -f compose.dev.yaml exec -T db `
  psql -U hotelins -d hotelins_restore_test `
  -c "SELECT COUNT(*) FROM pg_tables WHERE schemaname='public';"

# Perbandingan row count key tables
docker compose -f compose.yaml -f compose.dev.yaml exec -T db `
  psql -U hotelins -d hotelins_restore_test `
  -c "SELECT 'hotels_hotel' AS t, COUNT(*) FROM hotels_hotel
      UNION ALL SELECT 'reviews_review', COUNT(*) FROM reviews_review
      UNION ALL SELECT 'analysis_analysisjob', COUNT(*) FROM analysis_analysisjob
      UNION ALL SELECT 'auth_user', COUNT(*) FROM auth_user;"
```

**Hasil verifikasi 2026-12-01 (stack dev):**

| Tabel | Original | Restored |
|---|---|---|
| `hotels_hotel` | 1 | 1 ✅ |
| `reviews_review` | 2 | 2 ✅ |
| `analysis_analysisjob` | 2 | 2 ✅ |
| `auth_user` | 2 | 2 ✅ |
| Total tabel publik | 20 | 20 ✅ |

### Langkah 4 — Hapus database uji setelah selesai

```powershell
docker compose -f compose.yaml -f compose.dev.yaml exec -T db `
  dropdb -U hotelins hotelins_restore_test
```

---

## 3. Restore ke Production (Referensi)

> Langkah ini **hanya dijalankan saat disaster recovery** oleh anggota dengan akses production.

```bash
# 1. Buat backup terbaru SEBELUM restore apa pun
docker compose exec -T db pg_dump -U hotelins -d hotelins --no-password \
  > backup_before_restore_$(date +%Y%m%d_%H%M).sql

# 2. Stop worker agar tidak ada job yang berjalan selama restore
docker compose stop worker

# 3. Restore ke DB production (HATI-HATI — data lama tertimpa)
# Disarankan restore ke DB baru dulu, lalu rename
docker compose exec -T db createdb -U hotelins hotelins_new
cat backup_production.sql | \
  docker compose exec -T db psql -U hotelins -d hotelins_new

# 4. Verifikasi dulu di hotelins_new, baru rename (butuh akses postgres superuser)
# ATAU restart stack dengan DATABASE_URL yang menunjuk ke hotelins_new

# 5. Restart worker setelah restore terverifikasi
docker compose start worker
```

---

## 4. Rollback Model Bundle

Jika perlu rollback model ML bersamaan dengan restore DB:

```bash
# Lihat tag yang tersedia
git tag | grep m4

# Checkout bundle ke versi yang sesuai dengan backup DB
git checkout <tag> -- artifacts/models/indobert-benchmark/

# Rebuild dan restart worker
docker compose build worker
docker compose restart worker
```

Lihat [`docs/deployment.md`](./deployment.md) untuk prosedur deployment lengkap.

---

## 5. File yang Tidak Boleh Dikompromikan ke Git

```
# Di .gitignore — pastikan file ini tidak masuk repo:
backup_*.sql
*.dump
*.pg_dump
```

Simpan file backup di tempat aman di luar repository (misalnya Google Drive tim atau storage lokal terenkripsi).

---

## Keterbatasan

- Panduan ini diuji pada stack **Docker dev** (bukan production).
- Backup dihasilkan dengan `pg_dump` plain SQL (bukan custom format `--format=c`); untuk database besar, pertimbangkan `--format=c` dan `pg_restore --jobs=N` untuk restore paralel.
- Belum ada automasi jadwal backup (cron/cloud); ini di luar scope Sprint 3.
- Restore ke production memerlukan koordinasi tim dan window maintenance.

---

*Diuji oleh: A3 Udhena | Tanggal: 2026-12-01 | Stack: PostgreSQL 17.12 via Docker Compose*
