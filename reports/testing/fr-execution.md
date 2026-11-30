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

Hasil di bawah memetakan tes otomatis yang benar-benar dijalankan ke rencana [`test-plan.md`](test-plan.md). **Teruji parsial** berarti sebagian ekspektasi terbukti, tetapi kasus belum boleh dinyatakan lulus penuh. Tes dengan predictor fixture TEST tidak membuktikan kualitas atau ketersediaan bundle model nyata. Tidak ada UAT atau pemeriksaan browser manual pada sesi ini.

| Kasus | Status Q1.2 | Bukti dan batas saat ini |
|---|---|---|
| T-01 / FR-01 | Teruji parsial | `tests.test_u1_u3_pages` dan `apps.hotels.tests`: halaman hotel/kamar dan model hotel berjalan; fasilitas, kamar, dan aset hotel nyata belum tersedia, sehingga konten penuh belum terbukti. |
| T-02 / FR-02 | Teruji parsial | `test_review_list_reads_db_and_supports_rating_filter` serta tes list publik di `ReviewFlowTests` lulus; inspeksi browser atas seluruh field sensitif belum dilakukan. |
| T-03 / FR-03 | Lulus otomatis untuk API | `test_submit_creates_review_receipt_and_pending_job`, replay idempotent, dan rollback transaksi lulus; submit browser dan pemrosesan model nyata menunggu integrasi. |
| T-04 / FR-03 | Teruji parsial | `test_invalid_input_creates_no_review_or_job` membuktikan rating boolean ditolak tanpa write; variasi 0, 6, teks kosong, dan batas panjang belum seluruhnya dieksekusi dalam sesi ini. |
| T-05 / FR-04 | Teruji parsial | Tes parser CSV/JSON/JSONL serta `test_import_preview_commit_is_idempotent_and_tracks_rows` lulus; layar impor dan semua format sampai commit belum diuji lewat browser. |
| T-06 / FR-04 | Teruji parsial | Tes input rusak/batas parser dan `test_mixed_hotel_import_is_rejected_as_a_whole_file` lulus; upload lewat UI belum diuji. |
| T-07 / FR-05 | Teruji parsial | `test_admin_crud_version_conflict_and_failed_job_retry` dan tes edit/hapus lulus; form pengelolaan hotel dan tampilan admin lengkap belum tersedia/diuji. |
| T-08 / FR-06 | Belum diuji | Verifikasi preprocessing dan preservasi teks sumber sebagai satu skenario belum dijalankan. Image terbaru sudah memuat Sastrawi, tetapi test vector independen belum dieksekusi. |
| T-09 / FR-07 | Belum diuji | Test vector preprocessing bahasa Indonesia belum dieksekusi meskipun dependensi di image terbaru sudah terpasang. |
| T-10 / FR-08 | Teruji parsial | `ml.tests.test_contract` dan `tests.integration.test_worker_flow` lulus untuk tujuh aspek dengan fixture TEST; bundle/model nyata belum tersedia. |
| T-11 / FR-09 | Teruji parsial | Empat kelas dan penolakan prediksi invalid diuji lewat kontrak/worker; kualitas prediksi model nyata belum diuji. |
| T-12 / FR-10 | Teruji parsial | `apps.analytics.tests` lulus untuk oracle manual dan API; chart UI masih memakai fixture DEMO, sehingga tampilan data nyata belum terbukti. |
| T-13 / FR-11 | Teruji parsial | Service analytics lulus pada oracle/ranking; layar insight aktual belum diuji. |
| T-14 / FR-12 | Teruji parsial | Tes filter rating/query dan pagination di `ReviewFlowTests` lulus; filter lewat UI admin belum diuji. |
| T-15 / FR-12 | Teruji parsial | `test_aspect_and_polarity_filter_match_the_same_aspect` lulus pada API; UI admin belum diuji. |
| T-16 / FR-12 | Teruji parsial | `test_complaint_false_excludes_unanalyzed_reviews` lulus; kedua nilai filter dan UI admin belum diuji penuh. |
| T-17 / FR-13 | Lulus otomatis untuk login | `AccountAuthenticationTests` membuktikan login staf, redirect, session, dan penolakan nonstaff; walkthrough browser belum dilakukan. |
| T-18 / FR-13 | Lulus otomatis untuk logout | `AccountAuthenticationTests` membuktikan POST logout mengakhiri session, GET ditolak, dan CSRF berlaku; walkthrough browser belum dilakukan. |
| T-19 / FR-13 | Teruji parsial | Tes akses dashboard dan API admin membuktikan anon/nonstaff ditolak pada rute yang diuji; matriks seluruh layar admin belum selesai. |

## Tindak lanjut

1. A2/A5: sediakan bundle baseline nyata, integrasikan worker, dan ulangi alur Docker untuk I3.3; A1 menguji dan mencatat tujuh hasil serta dampak edit/retry/hapus.
2. A3/A4/A5: selesaikan layar/admin API/analitik yang masih parsial; A1 ulangi T-01–T-19 pada build yang lengkap dan catat kegagalan per kasus.
3. Ulangi T-01–T-19 setelah modul Sprint 2 lengkap; 93 tes Django dan 24 tes ML pada image terbaru membuktikan regresi otomatis saat ini, bukan kelulusan seluruh FR.

Q1.2 tetap **berjalan**, belum selesai. Belum ada klaim FR penuh, UAT, kualitas model, atau gate G2 lulus.

## Addendum integrasi 30 November 2026

Pada branch `feature/S2-integration-takeover`, `docker exec hotelins-web-1 python manage.py test apps tests` menemukan 105 tes: 104 lulus, satu smoke model opt-in dilewati pada run biasa. Suite ML 27 tes lulus. Tes opt-in `tests.integration.test_real_model_flow` dijalankan terpisah pada worker Docker dengan bundle `indobert-m23` dari pengguna dan database uji PostgreSQL: satu tes lulus. Submit publik membuat job, worker menyimpan tujuh aspek, API publik mengembalikan hasil, edit menghapus hasil lama, dan analitik hanya menghitung hasil versi terkini setelah pemrosesan ulang. Bukti command dan batas ada di [`integration.md`](integration.md).

Tambahan ini memperkuat bukti otomatis T-03, T-07, T-10–T-13, tetapi tidak mengubah status semua kasus menjadi lulus penuh. Dua teks sintetis bukan pengukuran kualitas model, pengujian variasi input T-04/T-06 belum lengkap, dan walkthrough browser T-01/T-05/T-07/T-12–T-19 belum dijalankan. UAT dan gate G2 tetap terbuka.

## Pembaruan integrasi lokal 30 November 2026

Pada branch lokal `feature/S2-integration-takeover`, suite Django bertambah menjadi 102 tes lulus. Tes baru membuktikan render dan akses halaman U2/U3.2, penyimpanan profil/fasilitas/kamar serta tampilan publik, dan antre ulang worker yang menolak claim lama. Dashboard kini mengambil endpoint analitik nyata, bukan fixture DEMO; angka contoh publik diganti data terhitung atau state kosong. Bukti command dan batasnya ada di [`integration.md`](integration.md).

T-01, T-05, T-07, T-12, T-13, dan T-19 tetap **teruji parsial** karena interaksi browser belum diperiksa. T-10/T-11 tetap parsial karena bundle rilis tidak tersedia pada workspace ini (`check_worker` mengembalikan `model_missing`). Status Q1.2 dan gate G2 belum berubah menjadi selesai.
