# Checklist koordinasi AC0.1

Pemilik A1 Guna; reviewer A4 Gek. Pembaruan 28 November 2026. Masih sebagian.

## Repository dan jalur review

- [x] main dari baseline 7033481, bukan hasil integrasi; default branch API terverifikasi main.
- [x] Proteksi main: wajib PR, satu approval, stale approval dibatalkan, check test strict wajib, enforce admin, force-push/delete dilarang.
- [x] Draft PR integrasi [#3](https://github.com/gunammr/hotelins/pull/3): sprint-0 → main.
- [x] 24 issue induk online dengan owner/reviewer, output/DoD, checklist dan label; lihat `docs/github-issues.md`.
- [ ] Lima anggota dapat clone dan membuka PR. Akses aktif dikonfirmasi API untuk gunammr, Turziiee, Kaa-n, cocokresna; undangan gunggek telah dikirim, menunggu diterima.
- [ ] Review modul dan merge integrasi. PR #1/#2 tetap terbuka sampai approval dan cakupan perubahan terkonfirmasi.
- [ ] Kebijakan private dipenuhi. Repo masih public; perubahan belum dilakukan karena dukungan proteksi pada repo private/paket GitHub perlu dipastikan.

Username dikonfirmasi pengguna: A1 gunammr, A2 Turziiee, A3 Kaa-n, A4 gunggek, A5 cocokresna.
Keberadaan akun bukan bukti undangan diterima atau akses aktif.

## Kalender dan akademik

- [ ] Tenggat pengumpulan dan jadwal presentasi dikonfirmasi pengguna/dosen.
- [ ] Template IEEE dan format peer-review resmi tersedia.
- [ ] NIM pengumpul dikonfirmasi, tidak ditebak dari daftar anggota.
- [x] Metadata sumber/lisensi dan batas klaim dicatat pada `docs/dataset-provenance.md`.
- [ ] Izin distribusi tambahan dikonfirmasi bila dibutuhkan; raw/processed tetap tidak di Git.
- [ ] Literatur minimum 10 artikel diverifikasi anggota.
- [ ] Artikel ditulis anggota; eksperimen/UAT/similarity tidak dikarang.

CI hijau tidak menggantikan review manusia, manifest disetujui A2, dan Docker dua laptop. G0 belum ditutup.

PR data A1 [#28](https://github.com/gunammr/hotelins/pull/28) menuju sprint-0; reviewer Turziiee. CI PR untuk commit implementasi 39c08a3 sukses. PR integrasi #3 meminta review Turziiee, Kaa-n, cocokresna; permintaan bukan approval.
