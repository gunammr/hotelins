# Integrasi Sprint 2 — bukti lokal parsial

Tanggal: 30 November 2026 (Asia/Makassar). Branch lokal: `feature/S2-integration-takeover`. Atas instruksi pengguna, coding agent menggabungkan PR #43 (baseline), head PR #50 `d422f23` beserta perbaikan lint lokal `1bbb6cf`, dan commit Q1.2 `a46da5d` untuk pengujian. Branch ini belum dipush atau digabung ke `sprint-2`.

## Pemeriksaan yang dijalankan

| Perintah / pemeriksaan | Hasil | Batas |
|---|---|---|
| `docker exec hotelins-web-1 python manage.py test apps tests` | 104 tes lulus pada database uji PostgreSQL setelah CRUD galeri | Predictor worker dalam tes memakai fixture; bukan bukti hasil model nyata. |
| `docker run ... python -m unittest discover -s ml/tests -p test_*.py` | 27 tes ML lulus | Loader baseline diuji dengan bundle fixture; saat tes ini dijalankan bundle rilis belum tersedia. |
| `docker exec hotelins-web-1 python manage.py test tests.integration.test_worker_flow tests.test_worker_health` | 20 tes lulus, termasuk antre ulang seluruh ulasan dan penolakan claim lama | Tidak memproses bundle rilis nyata. |
| `docker exec hotelins-web-1 python manage.py test tests.test_u2_pages tests.integration.test_review_flow` | 43 tes lulus | Render halaman dan perilaku API diuji; interaksi JS lewat browser belum dijalankan. |
| Ruff `check .`, format `--check .`, `node --check` untuk JS baru | Lint dan sintaks lulus setelah perbaikan lokal | Pemeriksaan format final diulang sebelum commit. |
| `docker compose -f compose.yaml -f compose.dev.yaml config --quiet` | Exit 0 | Init `migrate` + `seed_hotel` dan mount baru belum diuji lewat build/start ulang. |
| `GET /health/ready/`; `docker exec hotelins-worker-1 python manage.py check_worker` | HTTP 200; worker exit 1 `model_missing` | Saat pemeriksaan ini dijalankan, `artifacts/models/` kosong; alur end-to-end model nyata belum dijalankan. |

## Status skenario

- Submit, edit versi, hapus, impor, retry, antrean worker, dan agregasi memiliki tes otomatis yang lulus pada PostgreSQL. Perubahan UI U2/U3.2/B2.2 sudah dirender dalam tes; pemeriksaan klik browser dan aset visual masih terbuka.
- Alur tamu → worker dengan bundle nyata → tujuh aspek → dashboard masih **belum diuji** pada branch ini. Bundle dari pengguna diterima setelah tes awal; pemeriksaan statis dicatat di bawah, sedangkan smoke runtime belum tersedia. Tidak ada klaim kualitas model atau NFR dari tes fixture.
- Form galeri dapat menambah, mengubah, dan menghapus foto dari allowlist; foto terdaftar tampil di halaman publik. Tes memakai key aset fixture. Allowlist produksi masih kosong, sehingga foto operasional memerlukan file dan sumber yang disetujui tim.
- Walkthrough browser lokal belum dijalankan. Host akses browser otomatis tidak tersedia; upaya memilih jendela Edge yang sedang terbuka ditolak auto-review karena jendela itu juga memuat WhatsApp dan banyak tab pribadi. Tidak ada interaksi pada jendela tersebut.
- PR #50 di GitHub masih memiliki CI gagal pada head sebelum perbaikan lint lokal. Perubahan lintas pemilik memerlukan pemeriksaan pemilik terkait sebelum merge ke `sprint-2`.

I3.3 tetap parsial sampai smoke Docker dengan bundle rilis, pemeriksaan UI, dan retest skenario gate G2 selesai. Tidak ada UAT atau pengukuran deployment dalam laporan ini.

## Bundle IndoBERT dari pengguna

Pengguna menyediakan `selected.zip` pada 30 November 2026. Path folder yang disebutkan tidak ada di komputer ini, sehingga ZIP dipakai sebagai sumber. SHA-256 ZIP: `6e79d8529b8f22b8ff24de4e884340c366a63d9bf9236d945bc93c59e87182fa`. Arsip berisi tujuh file di bawah `selected/`, tanpa nama duplikat, path traversal, atau symlink. Isinya diekstrak ke `artifacts/models/indobert-m23/` yang diabaikan Git; ketujuh file cocok ukuran dan SHA-256 dengan entri ZIP. SHA-256 `classifier.safetensors`: `36255b9aeffde2e5b8e1f78230f0ba26b70a0edfa771a3ac6d50161808cf219b`.

Pemeriksaan header tanpa menjalankan model menunjukkan 213 tensor dengan offset berurutan, tujuh head masing-masing empat kelas, dan dimensi embedding sesuai `config.json`. `experiment.json` cocok dengan `ml/configs/indobert.json` dan memakai panjang maksimum 256. Ini bukti struktur/keutuhan salinan, bukan verifikasi asal training atau kualitas model. `summary.json` dan `epochs.jsonl` tidak ada di ZIP ini.

Smoke loader/prediksi dan alur worker pada bundle ini **belum dijalankan**. Pemeriksaan persetujuan otomatis menolak perintah Docker karena batas penggunaan sampai 23.27; perintah tidak dieksekusi dan penolakan bukan penilaian bahwa bundle tidak aman. Uji dilanjutkan saat eksekusi Docker kembali tersedia.
