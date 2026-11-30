# Integrasi Sprint 2 — riwayat bukti dan status terbaru

Catatan awal dibuat 30 November 2026 (Asia/Makassar), saat branch `feature/S2-integration-takeover` belum digabung ke `sprint-2`. Atas instruksi pengguna, coding agent menggabungkan PR #43 (baseline), head PR #50 `d422f23` beserta perbaikan lint lokal `1bbb6cf`, dan commit Q1.2 `a46da5d` untuk pengujian. Bagian akhir mencatat verifikasi setelah PR #52 masuk.

## Pemeriksaan yang dijalankan

| Perintah / pemeriksaan | Hasil | Batas |
|---|---|---|
| `docker exec hotelins-web-1 python manage.py test apps tests` | 105 tes ditemukan: 104 lulus, satu smoke opt-in dilewati pada database uji PostgreSQL | Run biasa memakai predictor fixture; smoke model nyata dijalankan terpisah di bawah. |
| `docker run ... python -m unittest discover -s ml/tests -p test_*.py` | 27 tes ML lulus | Loader baseline diuji dengan bundle fixture; saat tes ini dijalankan bundle rilis belum tersedia. |
| `docker exec hotelins-web-1 python manage.py test tests.integration.test_worker_flow tests.test_worker_health` | 20 tes lulus, termasuk antre ulang seluruh ulasan dan penolakan claim lama | Tidak memproses bundle rilis nyata. |
| `docker exec hotelins-web-1 python manage.py test tests.test_u2_pages tests.integration.test_review_flow` | 43 tes lulus | Render halaman dan perilaku API diuji; interaksi JS lewat browser belum dijalankan. |
| Ruff `check .`, format `--check .`, `node --check` untuk JS baru | Lint dan sintaks lulus setelah perbaikan lokal | Pemeriksaan format final diulang sebelum commit. |
| `docker compose -f compose.yaml -f compose.dev.yaml config --quiet` | Exit 0, termasuk dengan `MODEL_VERSION=indobert-m23` | Init dan mount kemudian diuji pada dev stack; lihat bagian runtime. |
| `GET /health/ready/`; `docker exec hotelins-worker-1 python manage.py check_worker` | HTTP 200; worker ready setelah model dimuat | Sebelum bundle diterima, worker pernah keluar 1 `model_missing`; saat restart sempat `model_loading`. |

## Status skenario pada snapshot awal, sebelum PR #52 masuk

- Submit, edit versi, hapus, impor, retry, antrean worker, dan agregasi memiliki tes otomatis yang lulus pada PostgreSQL. Perubahan UI U2/U3.2/B2.2 sudah dirender dalam tes; pemeriksaan klik browser dan aset visual masih terbuka.
- Alur submit publik → worker dengan bundle nyata → tujuh aspek → API publik/analitik lulus pada database uji; dashboard visual lewat browser masih **belum diuji**. Tidak ada klaim kualitas model atau NFR dari dua contoh smoke.
- Form galeri dapat menambah, mengubah, dan menghapus foto dari allowlist; foto terdaftar tampil di halaman publik. Tes memakai key aset fixture. Allowlist produksi masih kosong, sehingga foto operasional memerlukan file dan sumber yang disetujui tim.
- Walkthrough browser lokal belum dijalankan. Host akses browser otomatis tidak tersedia; upaya memilih jendela Edge yang sedang terbuka ditolak auto-review karena jendela itu juga memuat WhatsApp dan banyak tab pribadi. Tidak ada interaksi pada jendela tersebut.
- PR #50 di GitHub masih memiliki CI gagal pada head sebelum perbaikan lint lokal. Perubahan lintas pemilik memerlukan pemeriksaan pemilik terkait sebelum merge ke `sprint-2`.

I3.3 tetap parsial sampai pemeriksaan UI dan retest skenario gate G2 selesai. Tidak ada UAT atau pengukuran deployment dalam laporan ini.

## Bundle IndoBERT dari pengguna

Pengguna menyediakan `selected.zip` pada 30 November 2026. Path folder yang disebutkan tidak ada di komputer ini, sehingga ZIP dipakai sebagai sumber. SHA-256 ZIP: `6e79d8529b8f22b8ff24de4e884340c366a63d9bf9236d945bc93c59e87182fa`. Arsip berisi tujuh file di bawah `selected/`, tanpa nama duplikat, path traversal, atau symlink. Isinya diekstrak ke `artifacts/models/indobert-m23/` yang diabaikan Git; ketujuh file cocok ukuran dan SHA-256 dengan entri ZIP. SHA-256 `classifier.safetensors`: `36255b9aeffde2e5b8e1f78230f0ba26b70a0edfa771a3ac6d50161808cf219b`.

Pemeriksaan header tanpa menjalankan model menunjukkan 213 tensor dengan offset berurutan, tujuh head masing-masing empat kelas, dan dimensi embedding sesuai `config.json`. `experiment.json` cocok dengan `ml/configs/indobert.json` dan memakai panjang maksimum 256. Ini bukti struktur/keutuhan salinan, bukan verifikasi asal training atau kualitas model. `summary.json` dan `epochs.jsonl` tidak ada di ZIP ini.

Pemeriksaan persetujuan otomatis sempat menolak perintah Docker karena batas penggunaan; perintah itu tidak dieksekusi dan penolakan bukan penilaian bahwa bundle tidak aman. Setelah batas dipulihkan, uji runtime berikut dijalankan.

## Uji runtime IndoBERT pada Docker development

- Image worker lama tidak memiliki `torch` dan smoke pertama gagal `dependency_missing` sebelum model dimuat. `docker compose -f compose.yaml -f compose.dev.yaml build worker` membangun target inference dari lock CPU; `torch==2.7.1+cpu` tersedia setelahnya.
- `docker run --rm --network none --memory 2g --cpus 2` dengan kode dan bundle ter-mount baca saja, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`: dua teks sintetis menghasilkan masing-masing tujuh aspek valid dengan `model_version=indobert-m23`. Load 18,192 detik, inference total dua teks 0,401 detik, peak RSS 1.339,0 MiB; exit 0. Ini smoke dua contoh, bukan benchmark NFR atau metrik kualitas.
- `docker compose -f compose.yaml -f compose.dev.yaml run --rm --no-deps -e HOTELINS_REAL_MODEL_SMOKE=1 -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 worker python manage.py test tests.integration.test_real_model_flow`: satu tes lulus pada database uji PostgreSQL yang dibuat lalu dihapus Django. Submit publik membuat job pending; worker dengan predictor nyata menulis tujuh aspek; API publik memuat hasil; edit menghapus hasil lama dan menjadwalkan versi baru; analitik mengecualikan hasil lama lalu memasukkan hasil baru setelah worker selesai. Tidak ada perubahan review operasional.
- `.env` lokal yang diabaikan Git disetel `MODEL_VERSION=indobert-m23`. `docker compose ... up -d --no-deps --force-recreate web worker` berhasil tanpa menjalankan init atau mengganti volume database. `check_worker` menjadi ready setelah fase `model_loading`; web membaca versi yang sama, mount `/models` terbukti read-only, dan `/health/ready/` HTTP 200. Saat dicek sebelum restart, database development berisi 0 review dan 0 job.
- `docker compose ... run --rm --no-deps init` dua kali: pertama tidak ada migration baru dan membuat satu hotel demo; kedua tidak ada migration baru dan melaporkan hotel sudah ada tanpa perubahan. `docker exec hotelins-web-1 python manage.py test apps tests`: 105 ditemukan, 104 lulus dan satu smoke opt-in dilewati, exit 0. Ruff check/format untuk tes baru lulus.

Belum ada pemeriksaan klik browser, UAT, benchmark NFR di stack ini, atau review pemilik lintas modul. Status gate G2 tetap terbuka.

## Pemeriksaan setelah PR #52 masuk ke `sprint-2`

Tanggal: 30 November 2026, branch `sprint-2`, basis commit `887b198` dengan perubahan lokal yang belum dipush.

- `docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py test apps tests`: 106 tes ditemukan, 105 lulus dan satu smoke opt-in dilewati; exit 0.
- `docker compose -f compose.yaml -f compose.dev.yaml exec -T web python -m unittest discover -s ml/tests -p "test_*.py"`: 29 tes lulus; exit 0.
- `docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py test tests.integration.test_review_flow`: 41 tes lulus pada PostgreSQL test database; exit 0. Assertion mencakup agregat retry, `model_version` admin, dan teks sumber review tersimpan tanpa preprocessing.
- Vector test preprocessing awalnya mereproduksi whitespace ganda/akhir setelah URL diganti token `url`; `baseline_text` diperbaiki untuk merapikan hasil substitusi. Reproducer dan vector ablation Sastrawi kini lulus.
- Ruff check dan format pada file yang berubah serta `git diff --check`: lulus. Readiness web HTTP 200.
- `check_worker` pada runtime aktif gagal dengan `model_missing`. Mount `/models` bersifat read-only dan sumber host-nya `artifacts/models`, yang kosong di checkout saat pemeriksaan; smoke model nyata dari bagian sebelumnya karena itu tidak dapat diulang saat ini. Tidak ada bundle yang dibuat atau dimasukkan ke Git.
- Bukti browser yang sudah ada (`reports/testing/a4-ui-evidence.md`) hanya mencakup enam halaman publik untuk keyboard/overflow; interaksi UI admin dan dashboard analitik belum dicakup. Selenium tidak terpasang di `.venv` checkout ini.

Tes pada database uji memverifikasi integrasi backend dan readiness web HTTP 200, tetapi belum memenuhi G2: smoke model nyata tetap historis dan belum dapat diulang, walkthrough browser untuk U2/U3.2/dashboard belum tersedia, serta tidak ada UAT atau benchmark NFR yang diklaim.
