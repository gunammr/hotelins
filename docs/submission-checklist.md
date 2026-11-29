# Checklist koordinasi AC0.1

Pemilik A1 Guna; reviewer A4 Gek. Pembaruan 29 November 2026. Masih sebagian.

## Repository dan jalur review

- [x] main dari baseline 7033481, bukan hasil integrasi; default branch API terverifikasi main.
- [x] Proteksi main: wajib PR, satu approval, stale approval dibatalkan, check test strict wajib, enforce admin, force-push/delete dilarang.
- [x] PR integrasi [#3](https://github.com/gunammr/hotelins/pull/3): sprint-0 → main, merged pada 29 November (`0c5f79b`); dua check `test` pada head PR sukses.
- [x] 24 issue induk online dengan owner/reviewer, output/DoD, checklist dan label; lihat `docs/github-issues.md`.
- [ ] Lima anggota dapat clone dan membuka PR. Pemeriksaan izin GitHub 29 November: `gunammr` admin; `Turziiee`, `Kaa-n`, dan `cocokresna` write; `suandewi24126-tech` write. `gunggek` hanya terlapor read pada repo public, yang belum membuktikan akses kolaborator. Konfirmasi bahwa `suandewi24126-tech` adalah akun A4 Gek, lalu minta setiap anggota membuktikan clone/PR sendiri.
- [ ] Review modul lengkap. PR #3 sudah merged; review A5 untuk F1/F2 pada commit `15b10bc` berstatus `DISMISSED`. PR #1/#2 kini juga sudah merged ke branch lama; jangan melakukan merge ulang.
- [ ] Kebijakan private dipenuhi. Repo masih public; perubahan belum dilakukan karena dukungan proteksi pada repo private/paket GitHub perlu dipastikan.

Username yang tercatat sebelumnya: A1 gunammr, A2 Turziiee, A3 Kaa-n, A4 gunggek, A5 cocokresna. Hubungan `suandewi24126-tech` dengan A4 belum dibuktikan dalam checklist. Izin GitHub yang terlihat bukan bukti setiap anggota berhasil clone atau membuka PR.

## Kalender dan akademik

- [x] Informasi jadwal dari Guna (29 November 2026, Asia/Makassar): presentasi Selasa, 1 Desember 2026 pukul 10.30–13.00; tenggat pengumpulan Selasa, 1 Desember 2026 pukul 23.59. Salinan pengumuman resmi/tautan LMS belum dilampirkan.
- [ ] Status pengumpulan terbaru diperiksa di LMS dan bukti unggah/receipt dicatat. Guna terakhir melihat status belum dikumpulkan pada 19 November; itu bukan bukti status hari ini.
- [ ] Template IEEE dan format peer-review resmi tersedia.
- [ ] NIM pengumpul dikonfirmasi, tidak ditebak dari daftar anggota.
- [x] Metadata sumber/lisensi dan batas klaim dicatat pada `docs/dataset-provenance.md`.
- [ ] Izin distribusi tambahan dikonfirmasi bila dibutuhkan; raw/processed tetap tidak di Git.
- [ ] Literatur minimum 10 artikel diverifikasi anggota.
- [ ] Artikel ditulis anggota; eksperimen/UAT/similarity tidak dikarang.

CI hijau tidak menggantikan review manusia, manifest disetujui A2, dan Docker dua laptop. G0 belum ditutup.

PR data A1 [#28](https://github.com/gunammr/hotelins/pull/28) telah merged ke `sprint-0`; hasilnya masuk `main` melalui PR #3. A2 menyetujui hasil manifest di head PR #3. PR #3 meminta review Turziiee, Kaa-n, cocokresna; approval A5 F1/F2 kemudian tercatat `DISMISSED` dan belum ada approval A5 lebih baru.

Pemeriksaan gate terbaru dan tindak lanjut tiap anggota: [g0-closeout-2026-11-29.md](g0-closeout-2026-11-29.md). Sprint 0 tetap aktif.
