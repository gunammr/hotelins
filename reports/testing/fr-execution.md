# Eksekusi awal kasus FR — Q1.2

Tanggal: 30 November 2026. Pelaksana: A1 Guna (dibantu coding agent). Basis kode: `origin/sprint-2` pada `7676152`, branch kerja `feature/Q1.2-fr-execution`.

## Lingkungan dan hasil perintah

- PostgreSQL 17 pada Docker Compose. Percobaan build pertama gagal (exit 1) karena unduhan Django dari `files.pythonhosted.org` timeout. **Percobaan ulang** `docker compose -f compose.yaml -f compose.dev.yaml up --build -d` berhasil (exit 0) dengan lock terbaru termasuk Sastrawi 1.0.1; `db` healthy, `init` exit 0, `web`/`worker` hidup. Build ini memakai cache layer dasar Docker; ini bukan pengukuran fitur akhir atau uji dari checkout bersih.
- `docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py test tests.test_u1_u3_pages tests.integration.test_review_flow` → exit 0, **46 tes lulus** pada database uji PostgreSQL yang dibuat/dihapus oleh Django.
- `docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py test apps.hotels.tests apps.analytics.tests tests.integration.test_worker_flow` → exit 0, **28 tes lulus** pada database uji PostgreSQL.
- `docker compose -f compose.yaml -f compose.dev.yaml exec -T web python -m unittest ml.tests.test_contract` → exit 0, **4 tes kontrak lulus**.
- Setelah build ulang: `docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py test apps tests` → exit 0, **93 tes Django lulus** pada database uji PostgreSQL.
- Setelah build ulang: `docker compose -f compose.yaml -f compose.dev.yaml exec -T web python -m unittest discover -s ml/tests -p "test_*.py"` → exit 0, **24 tes ML lulus**.
- `GET http://127.0.0.1:8000/health/ready/` → HTTP 200, `{"status": "ok"}`. `check_worker` → exit 1 `model_missing`, status yang diharapkan karena bundle belum ada; proses worker tetap hidup.

Hasil di bawah memetakan tes otomatis yang benar-benar dijalankan ke rencana [`test-plan.md`](test-plan.md). **Teruji parsial** berarti sebagian ekspektasi terbukti, tetapi kasus belum boleh dinyatakan lulus penuh. Tes dengan predictor fixture TEST tidak membuktikan kualitas atau ketersediaan bundle model nyata. Belum ada UAT atau walkthrough browser manual; hasil browser smoke otomatis terbaru ada pada addendum di bawah.

| Kasus | Status Q1.2 | Bukti dan batas saat ini |
|---|---|---|
| T-01 / FR-01 | Teruji parsial | Setelah integrasi PR #52, tes halaman dan model hotel/fasilitas/kamar lulus; aset foto produksi dan walkthrough browser belum tersedia. |
| T-02 / FR-02 | Teruji parsial | `test_review_list_reads_db_and_supports_rating_filter` serta tes list publik di `ReviewFlowTests` lulus; inspeksi browser atas seluruh field sensitif belum dilakukan. |
| T-03 / FR-03 | Teruji parsial | API, replay idempotent, dan rollback transaksi lulus; browser mengirim review sintetis dan melihat status pending. Alur model nyata pernah lulus di Docker (lihat `integration.md`), tetapi bundle tidak tersedia untuk pengulangan saat ini. |
| T-04 / FR-03 | Teruji parsial | `test_invalid_input_creates_no_review_or_job` membuktikan rating boolean ditolak tanpa write; variasi 0, 6, teks kosong, dan batas panjang belum seluruhnya dieksekusi dalam sesi ini. |
| T-05 / FR-04 | Teruji parsial | Tes parser CSV/JSON/JSONL serta `test_import_preview_commit_is_idempotent_and_tracks_rows` lulus; browser mem-preview satu CSV sintetis tanpa commit. Alur commit dan JSON/JSONL lewat UI belum diuji. |
| T-06 / FR-04 | Teruji parsial | Tes input rusak/batas parser dan `test_mixed_hotel_import_is_rejected_as_a_whole_file` lulus; upload file invalid lewat browser belum diuji. |
| T-07 / FR-05 | Teruji parsial | Browser menguji detail, retry dari status gagal yang dipaksa khusus smoke, edit, dan hapus review sintetis; API/version conflict juga teruji. Tampilan `model_version` nyata dan form hotel belum diperiksa lewat browser. |
| T-08 / FR-06 | Lulus otomatis | `ml.tests.test_preprocessing` membuktikan NFKC, casefold, whitespace, token URL, negasi, angka dan tanda baca; `test_submit_stores_source_text_without_model_preprocessing` membuktikan `review_text` tidak dinormalisasi saat disimpan. |
| T-09 / FR-07 | Lulus otomatis | `ml.tests.test_preprocessing` memverifikasi vector ablation: casefold, stemming `membersihkan` → `bersih`, stopword `dan` hilang, negasi `tidak` dipertahankan, tanda baca kalimat diabaikan. |
| T-10 / FR-08 | Teruji parsial | Kontrak dan worker diuji; alur Docker dengan bundle nyata dan tujuh aspek pernah lulus (`integration.md`), tetapi bundle kini tidak tersedia untuk pengulangan. Browser smoke saat ini hanya menguji status pending/failed sintetis. |
| T-11 / FR-09 | Teruji parsial | Empat kelas, penolakan prediksi invalid, dan bentuk hasil nyata diuji; smoke kecil bukan evaluasi kualitas model. |
| T-12 / FR-10 | Teruji parsial | Oracle analitik dan API lulus; browser membuka dashboard dan halaman sentimen/aspek dengan endpoint nyata, filter rating merespons 200. Walkthrough memakai review tanpa hasil model, bukan oracle visual hitung manual. |
| T-13 / FR-11 | Teruji parsial | Service, endpoint, dan halaman keluhan lulus; browser membuka halaman dan endpoint nyata, tetapi isi insight dengan hasil model serta interpretasi pengguna belum diuji. |
| T-14 / FR-12 | Teruji parsial | Tes filter rating/query dan pagination di `ReviewFlowTests` lulus; browser smoke menguji query/rating pada daftar admin dan rating pada empat halaman analitik. Pagination browser belum diuji. |
| T-15 / FR-12 | Teruji parsial | `test_aspect_and_polarity_filter_match_the_same_aspect` lulus pada API; UI admin belum diuji. |
| T-16 / FR-12 | Teruji parsial | `test_complaint_false_excludes_unanalyzed_reviews` lulus; kedua nilai filter dan UI admin belum diuji penuh. |
| T-17 / FR-13 | Teruji parsial | `AccountAuthenticationTests` membuktikan login staf, redirect, session, dan penolakan nonstaff; login browser memakai akun sementara berhasil. Penolakan nonstaff pada browser belum diuji. |
| T-18 / FR-13 | Lulus otomatis untuk logout | `AccountAuthenticationTests` membuktikan POST logout mengakhiri session, GET ditolak, dan CSRF berlaku; walkthrough browser belum dilakukan. |
| T-19 / FR-13 | Teruji parsial | Tes akses dashboard dan API admin membuktikan anon/nonstaff ditolak pada rute yang diuji; matriks seluruh layar admin belum selesai. |

## Tindak lanjut

1. Pulihkan bundle tepercaya melalui kanal privat, ulangi smoke Docker nyata, dan catat hasil tanpa memasukkan model ke Git.
2. Walkthrough browser admin/impor/analitik sudah ada; setelah bundle pulih, uji tampilan hasil model nyata. Walkthrough halaman hotel dan aset foto tetap terbuka; cek foto hanya bila sumbernya sudah diverifikasi.
3. Ulangi kasus FR yang belum diuji setelah walkthrough; suite otomatis tidak menggantikan pemeriksaan UI/UAT.

Q1.2 tetap **berjalan**, belum selesai. Belum ada klaim FR penuh, UAT, kualitas model, atau gate G2 lulus.

## Addendum integrasi 30 November 2026

Pada branch `feature/S2-integration-takeover`, `docker exec hotelins-web-1 python manage.py test apps tests` menemukan 105 tes: 104 lulus, satu smoke model opt-in dilewati pada run biasa. Suite ML 27 tes lulus. Tes opt-in `tests.integration.test_real_model_flow` dijalankan terpisah pada worker Docker dengan bundle `indobert-m23` dari pengguna dan database uji PostgreSQL: satu tes lulus. Submit publik membuat job, worker menyimpan tujuh aspek, API publik mengembalikan hasil, edit menghapus hasil lama, dan analitik hanya menghitung hasil versi terkini setelah pemrosesan ulang. Bukti command dan batas ada di [`integration.md`](integration.md).

Tambahan ini memperkuat bukti otomatis T-03, T-07, T-10–T-13, tetapi tidak mengubah status semua kasus menjadi lulus penuh. Dua teks sintetis bukan pengukuran kualitas model, pengujian variasi input T-04/T-06 belum lengkap, dan walkthrough browser T-01/T-05/T-07/T-12–T-19 belum dijalankan. UAT dan gate G2 tetap terbuka.

## Pembaruan integrasi lokal 30 November 2026

Pada branch lokal `feature/S2-integration-takeover`, suite Django bertambah menjadi 102 tes lulus. Tes baru membuktikan render dan akses halaman U2/U3.2, penyimpanan profil/fasilitas/kamar serta tampilan publik, dan antre ulang worker yang menolak claim lama. Dashboard kini mengambil endpoint analitik nyata, bukan fixture DEMO; angka contoh publik diganti data terhitung atau state kosong. Bukti command dan batasnya ada di [`integration.md`](integration.md).

T-01, T-05, T-07, T-12, T-13, dan T-19 tetap **teruji parsial** karena interaksi browser belum diperiksa. T-10/T-11 tetap parsial karena bundle rilis tidak tersedia pada workspace ini (`check_worker` mengembalikan `model_missing`). Status Q1.2 dan gate G2 belum berubah menjadi selesai.

## Verifikasi regresi setelah merge PR #52

Pada branch `sprint-2`, basis commit `887b198` dengan perubahan lokal, `docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py test apps tests` menemukan 106 tes: 105 lulus dan satu smoke opt-in dilewati. `docker compose -f compose.yaml -f compose.dev.yaml exec -T web python -m unittest discover -s ml/tests -p "test_*.py"` lulus 29 tes; `docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py test tests.integration.test_review_flow` lulus 41 tes. Assertion mencakup agregat retry, `model_version` admin, dan teks sumber review tersimpan tanpa preprocessing. Vector preprocessing menangkap spasi ganda/akhir setelah token URL dimasukkan; fungsi diperbaiki dan tes regresi lulus. Ruff check/format dan `git diff --check` lulus. Kasus yang memerlukan browser/input tambahan tetap parsial; worker aktif `model_missing` karena mount `/models` kosong, sehingga G2 masih terbuka.

## Addendum browser smoke internal — 30 November 2026

`scripts/g2_ui_walkthrough.py` exit 0 dan menghasilkan [`g2-ui-walkthrough.json`](g2-ui-walkthrough.json): empat halaman dashboard/analitik beserta filter rating; login, submit publik sintetis, daftar/filter/detail/retry/edit/hapus admin; preview CSV satu baris tanpa commit. Akun/review/batch sementara bersih setelah pengujian. Ini memperbarui bukti browser untuk U2/U3.2 dan sebagian T-03/T-05/T-07/T-12–T-14/T-17, tetapi tidak menutup FR yang belum seluruh cakupannya diuji. Status gagal dibuat paksa hanya untuk menguji tombol retry; tidak membuktikan worker, inference, atau tampilan `model_version` nyata. Tidak ada responden UAT atau benchmark dalam run ini; `check_worker` tetap `model_missing`.
