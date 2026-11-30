# Integrasi Sprint 2 — bukti lokal parsial

Tanggal: 30 November 2026 (Asia/Makassar). Branch lokal: `feature/S2-integration-takeover`. Atas instruksi pengguna, coding agent menggabungkan PR #43 (baseline), head PR #50 `d422f23` beserta perbaikan lint lokal `1bbb6cf`, dan commit Q1.2 `a46da5d` untuk pengujian. Branch ini belum dipush atau digabung ke `sprint-2`.

## Pemeriksaan yang dijalankan

| Perintah / pemeriksaan | Hasil | Batas |
|---|---|---|
| `docker exec hotelins-web-1 python manage.py test apps tests` | 104 tes lulus pada database uji PostgreSQL setelah CRUD galeri | Predictor worker dalam tes memakai fixture; bukan bukti hasil model nyata. |
| `docker run ... python -m unittest discover -s ml/tests -p test_*.py` | 27 tes ML lulus | Loader baseline diuji dengan bundle fixture; bundle rilis tidak tersedia di workspace ini. |
| `docker exec hotelins-web-1 python manage.py test tests.integration.test_worker_flow tests.test_worker_health` | 20 tes lulus, termasuk antre ulang seluruh ulasan dan penolakan claim lama | Tidak memproses bundle rilis nyata. |
| `docker exec hotelins-web-1 python manage.py test tests.test_u2_pages tests.integration.test_review_flow` | 43 tes lulus | Render halaman dan perilaku API diuji; interaksi JS lewat browser belum dijalankan. |
| Ruff `check .`, format `--check .`, `node --check` untuk JS baru | Lint dan sintaks lulus setelah perbaikan lokal | Pemeriksaan format final diulang sebelum commit. |
| `docker compose -f compose.yaml -f compose.dev.yaml config --quiet` | Exit 0 | Init `migrate` + `seed_hotel` dan mount baru belum diuji lewat build/start ulang. |
| `GET /health/ready/`; `docker exec hotelins-worker-1 python manage.py check_worker` | HTTP 200; worker exit 1 `model_missing` | `artifacts/models/` kosong; alur end-to-end model nyata belum dijalankan. |

## Status skenario

- Submit, edit versi, hapus, impor, retry, antrean worker, dan agregasi memiliki tes otomatis yang lulus pada PostgreSQL. Perubahan UI U2/U3.2/B2.2 sudah dirender dalam tes; pemeriksaan klik browser dan aset visual masih terbuka.
- Alur tamu → worker dengan bundle nyata → tujuh aspek → dashboard masih **belum diuji** pada branch ini. Bundle tepercaya dari tim diperlukan; verifikasi checksum dan versi harus dilakukan sebelum memuatnya. Tidak ada klaim kualitas model atau NFR dari tes fixture.
- Form galeri dapat menambah, mengubah, dan menghapus foto dari allowlist; foto terdaftar tampil di halaman publik. Tes memakai key aset fixture. Allowlist produksi masih kosong, sehingga foto operasional memerlukan file dan sumber yang disetujui tim.
- Walkthrough browser lokal belum dijalankan. Host akses browser otomatis tidak tersedia; upaya memilih jendela Edge yang sedang terbuka ditolak auto-review karena jendela itu juga memuat WhatsApp dan banyak tab pribadi. Tidak ada interaksi pada jendela tersebut.
- PR #50 di GitHub masih memiliki CI gagal pada head sebelum perbaikan lint lokal. Perubahan lintas pemilik memerlukan pemeriksaan pemilik terkait sebelum merge ke `sprint-2`.

I3.3 tetap parsial sampai smoke Docker dengan bundle rilis, pemeriksaan UI, dan retest skenario gate G2 selesai. Tidak ada UAT atau pengukuran deployment dalam laporan ini.
