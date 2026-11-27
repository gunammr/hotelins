# Handoff pekerjaan A1 — Sprint 0

Status 27 November 2026: QA draft dapat dijalankan, bukan dataset/model siap training.

## Untuk reviewer A2 (Agung)

1. Periksa normalisasi leakage dan exclusions pada `data/manifests/v1.draft.json`.
2. Jalankan unit tests serta `python -m ml.data --verify-manifest` sesuai `docs/data-qa.md`.
3. Setelah F2 merged, berikan interface enum/mapping sebenarnya. A1 mengganti pembaca RULES dengan kontrak F2; tidak membuat schema ML pengganti.
4. Integrasikan output bersih, checksum output, dan label expansion sesuai kontrak. Baru kemudian review manifest final. `training_ready` draft tetap false.

## Draft deskripsi PR

Judul: `feat(data): validasi dataset dan integritas draft manifest (M1.1)`

Validator QA memeriksa tiga split asli tanpa mengubah raw data, merencanakan
pengecualian duplikat/leakage, dan menyimpan checksum sumber. Opsi
`--verify-manifest` menolak manifest yang tidak cocok dengan sumber/hasil QA.
Disertakan template PR dan dokumen koordinasi AC0.1 yang sebelumnya belum terlacak.

Validasi: 10 unit test dan Ruff lulus; sumber 2480/100/400 dan train retained 2478.
Tidak ada training atau evaluasi test model. F2, output final, serta review A2
masih terbuka. AC0.1 juga menunggu reviewer A4, collaborator, dan konfigurasi GitHub.

## Git

Pekerjaan disimpan pada branch lokal `feature/M1.1-dataset-validation`.
Remote origin sudah terhubung; `git ls-remote origin` masih kosong pada pemeriksaan
27 November. Commit lokal tidak berarti sudah terkirim ke GitHub atau direview.

Sesuai RULES, main memerlukan commit pembuka minimal terlebih dahulu. Setelah
main remote tersedia, fetch dan integrasikan commit pekerjaan ini ke branch yang
berasal dari main; periksa konflik dokumen, lalu push branch fitur dan buat PR.
Jangan force-push, mengganti main, atau mengklaim PR bisa dibuat dari dua riwayat
tanpa hubungan. Pengoperasian Git dilakukan melalui terminal sesuai preferensi pengguna.
