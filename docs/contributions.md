# Catatan kontribusi HOTELINS

Catatan ini membedakan owner task dari pelaksana dan bukti review. Jangan mengklaim review atau pekerjaan manual anggota yang belum terjadi.

| Tanggal | Task / owner | Pelaksana | Output | Verifikasi | PR / reviewer | Status |
|---|---|---|---|---|---|---|
| 2026-11-26 | AC0.1 / A1 Guna | Coding agent atas instruksi pengguna | Template PR, checklist pengumpulan, katalog lokal 24 issue; remote origin lokal | `git ls-remote` exit 0 tanpa refs; katalog berisi 24 ID | Belum ada / A4 belum review | Sebagian; konfigurasi GitHub belum selesai |
| 2026-11-26 | M1.1 / A1 Guna | Coding agent atas instruksi pengguna | Validator, unit tests, draft manifest, panduan QA | 7 test lulus; QA sumber 2480/100/400; train retained 2478; hash cocok | Belum ada / A2 belum review | Sebagian; menunggu F2 dan output final |
| 2026-11-27 | M1.1 / A1 Guna | Coding agent atas instruksi pengguna | Verifikasi integritas manifest, regression tests, format kode dan handoff PR | Ruff 0.11.13 lulus; 10 test lulus; manifest sumber cocok | Commit lokal; belum push/PR, A2 belum review | Tetap sebagian; menunggu F2 dan main remote |

Bukti command dan batas pengujian: `reports/testing/data-qa.md`. Anggota wajib membaca, menjalankan, dan mampu menjelaskan hasil sebelum mengklaim pemahaman individu pada presentasi.
