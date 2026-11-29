# Catatan kontribusi HOTELINS

Catatan ini membedakan owner task dari pelaksana dan bukti review. Jangan mengklaim review atau pekerjaan manual anggota yang belum terjadi.

| Tanggal | Task / owner | Pelaksana | Output | Verifikasi | PR / reviewer | Status |
|---|---|---|---|---|---|---|
| 2026-11-26 | AC0.1 / A1 Guna | Coding agent atas instruksi pengguna | Template PR, checklist pengumpulan, katalog lokal 24 issue; remote origin lokal | `git ls-remote` exit 0 tanpa refs; katalog berisi 24 ID | Belum ada / A4 belum review | Sebagian; konfigurasi GitHub belum selesai |
| 2026-11-26 | M1.1 / A1 Guna | Coding agent atas instruksi pengguna | Validator, unit tests, draft manifest, panduan QA | 7 test lulus; QA sumber 2480/100/400; train retained 2478; hash cocok | Belum ada / A2 belum review | Sebagian; menunggu F2 dan output final |
| 2026-11-27 | M1.1 / A1 Guna | Coding agent atas instruksi pengguna | Verifikasi integritas manifest, regression tests, format kode dan handoff PR | Ruff 0.11.13 lulus; 10 test lulus; manifest sumber cocok | Commit lokal; belum push/PR, A2 belum review | Tetap sebagian; menunggu F2 dan main remote |
| 2026-11-28 | F2 / A2 Agung | Coding agent atas instruksi Agung | `ml/schema.py`, `ml/inference.py`, `ml/tests/test_contract.py` | 14 test ML lulus pada Python 3.12.16 tanpa site packages, Ruff 0.11.13 check dan format lulus | `c858911` / A5 belum review | Teruji lokal |
| 2026-11-28 | M2.1 / A2 Agung | Coding agent atas instruksi Agung | `reports/experiments/compute-plan.md` | nvidia-smi dan probe tensor Torch 2.7.1+cu126 exit 0 | Belum ada / A1 | Akses GPU terverifikasi di container |
| 2026-11-28 | G0 audit / A3 Udhena | Coding agent atas instruksi pengguna dan izin audit lintas anggota | Perbaikan lint worker A5, formatting management command, label DEMO pada preview F3; commit `cfb4baa` pada `sprint-0` | `.\.venv\Scripts\python.exe -B manage.py check` exit 0; `.\.venv\Scripts\python.exe -B manage.py test tests.test_health.HealthEndpointTests` 4/4 exit 0; `.\.venv\Scripts\python.exe -B -S -m unittest discover -s ml/tests -p "test_*.py"` 14/14 exit 0; Ruff check/format dan Compose config exit 0; `check_worker` melaporkan `model_missing` (exit 1) tanpa bundle. CI push di `32e940f` sukses, [run #3](https://github.com/gunammr/hotelins/actions/runs/46152550231); seluruh langkah workflow lulus. Preview statis diinspeksi pada 360 px dan 1366 px. | `sprint-0` dipush dan sinkron dengan origin; PR/review ke `main` masih tertunda karena `main` belum ada; review formal A5/A3/A2 belum tercatat | Audit parsial; gate G0 belum terpenuhi |
| 2026-11-29 | F3 / A4 Gek | Coding agent atas instruksi Gek (A4) | `tests/test_ui_foundation.py`; `STATICFILES_DIRS` ke `static/`; perbaikan komentar `base.html` agar tidak mem-parse tag palsu | `manage.py check` exit 0; `manage.py test tests.test_ui_foundation` 4/4 exit 0; Ruff check/format exit 0 | Branch `feature/F3-django-template-static-tests`; A3 belum review | Bukti render Django + `{% static %}` tersedia; F3 belum dicentang sampai review/merge |

Bukti command dan batas pengujian: `reports/testing/data-qa.md`. Anggota wajib membaca, menjalankan, dan mampu menjelaskan hasil sebelum mengklaim pemahaman individu pada presentasi.

## Pembaruan A1 28 November 2026

Coding agent atas instruksi Guna: membuat main dari 7033481, mengaktifkan default/proteksi, draft PR integrasi #3, dan 24 issue dengan checklist/label. Assignee A1/A2/A5 dan review request A2/A5 dikirim; akses A3/A4 masih diperiksa. Tidak mengklaim review sudah disetujui.

M1.1: memakai kontrak F2, ekspor deterministik tujuh target, manifest v1 dan hashes output; 17 test lulus, Ruff lulus, verifikasi manifest exit 0, raw hashes cocok. Output lokal tidak di Git. Reviewer A2 belum menyetujui, training_ready=false. Bukti pada reports/testing/data-qa.md; gate G0 tetap belum terpenuhi.

Koreksi akun: pengguna mengonfirmasi A3 Udhena adalah Kaa-n, bukan Udna. Akses Kaa-n aktif, empat issue A3 ditetapkan dan review PR #3 diminta. Gunggek masih menunggu menerima undangan. Total 20/24 issue memiliki assignee akun. PR A1 #28 telah dibuat dan reviewer Turziiee diminta; CI pull_request commit 39c08a3 sukses (run 46155461386). Review dan merge belum dilakukan.
Bukti command dan batas pengujian: `reports/testing/data-qa.md` (A1); F3 Django: `tests/test_ui_foundation.py`. Anggota wajib membaca, menjalankan, dan mampu menjelaskan hasil sebelum mengklaim pemahaman individu pada presentasi.

2026-11-29 — M3.1 / A2 Agung, implementasi lokal dibantu coding agent. Evaluator validation, 100 record sesuai manifest, verifikasi manual fixture 2/3 dan 13/42. Suite ML 18 tes lulus (exit 0). Ketiga contoh M3.2 dari PR #29 (452c026) dicoba langsung pada evaluator: macro-F1 cocok dengan 31/60, 1/4 dan 2/3. Ruff 0.17.6 check dan format --check lulus. Menunggu integrasi M3.2 dan review A1.

2026-11-29 — A2 Agung, coding agent atas instruksi Agung. Draft PR #30 untuk M3.1. M1.3 pada `ae55132` dan M2.2 pada `706e1d6` dikerjakan atas arahan Agung untuk melanjutkan eksperimen. Laporan agregat dan command ada di `reports/experiments/baseline-sprint1.md` serta `reports/experiments/indobert-smoke.md`. Smoke IndoBERT CPU dan reload prediksi baseline exit 0; 18 tes ML, Ruff check dan format --check lulus. Review A1 masih diperlukan.
