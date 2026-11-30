# Checklist koordinasi AC0.1

Pemilik A1 Guna; reviewer A4 Gek. Pembaruan 29 November 2026. Masih sebagian.

## Repository dan jalur review

- [x] main dari baseline 7033481, bukan hasil integrasi; default branch API terverifikasi main.
- [x] Proteksi main: wajib PR, satu approval, stale approval dibatalkan, check test strict wajib, enforce admin, force-push/delete dilarang.
- [x] PR integrasi [#3](https://github.com/gunammr/hotelins/pull/3): sprint-0 → main, merged pada 29 November (`0c5f79b`); dua check `test` pada head PR sukses.
- [x] 24 issue induk online dengan owner/reviewer, output/DoD, checklist dan label; lihat `docs/github-issues.md`.
- [x] Lima anggota dapat clone dan membuka PR. Akses aktif dikonfirmasi API untuk gunammr, Turziiee, Kaa-n, cocokresna; akses A4 dilaporkan pengguna sudah aktif 2026-11-30 dengan username `suandewi24126-tech` (belum diverifikasi lewat API; undangan lama ke `gunggek` tidak dipakai).
- [ ] Review modul lengkap. PR #3 sudah merged; review A5 untuk F1/F2 pada commit `15b10bc` berstatus `DISMISSED`. PR #1/#2 masih open dan menarget `feature/M1.1-dataset-validation`; pastikan tidak ada perubahan unik sebelum menutupnya sebagai superseded.
- [x] Kebijakan visibilitas diputuskan: repo tetap **public** (keputusan pengguna 2026-11-30; menyimpang dari rencana awal privat). Raw/processed dataset, secret, dan artefak model tidak boleh masuk Git.

Username dikonfirmasi pengguna: A1 gunammr, A2 Turziiee, A3 Kaa-n, A4 suandewi24126-tech (dikoreksi 2026-11-30; sebelumnya tercatat gunggek), A5 cocokresna. Assignee dan review request issue/PR milik A4 perlu dipasang ulang ke username ini.
Keberadaan akun bukan bukti undangan diterima atau akses aktif.

## Kalender dan akademik

- [x] Tanggal: presentasi/demo jatuh tempo 1 Desember 2026 pagi (sumber: pengguna 2026-11-30). Lebih pendek dari roadmap ±19 hari kerja: butuh keputusan penjadwalan ulang tertulis.
- [ ] Jam dan format presentasi (bahan yang dinilai, durasi) belum dirinci.
- [x] Template IEEE: contoh artikel IEEE conference A4 dosen di `docs/rtm/Artikel Ilmiah_Sains Data.pdf` (RTM menyebutnya "terlampir"); ini artikel contoh, bukan berkas templat kosong.
- [ ] Format peer-review resmi: menurut RTM dikirim dosen setelah presentasi demo proyek akhir; belum tersedia.
- [x] NIM pengumpul: ketua I Gusti Ngurah Agung Putra Hartayasa (A2), NIM 2408561079 (sumber: pengguna 2026-11-30; NIM dari sampul `docs/rtm/2408561_Kelompok 3_...pdf`). Penamaan berkas RTM: `NIM_Kelompok_Judul Tugas`.
- [x] Metadata sumber/lisensi dan batas klaim dicatat pada `docs/dataset-provenance.md`.
- [ ] Izin distribusi tambahan dikonfirmasi bila dibutuhkan; raw/processed tetap tidak di Git.
- [ ] Literatur minimum 10 artikel diverifikasi anggota.
- [ ] Artikel ditulis anggota; eksperimen/UAT/similarity tidak dikarang.

CI hijau tidak menggantikan review manusia, manifest disetujui A2, dan Docker dua laptop. Docker dua laptop dilaporkan berhasil 2026-11-30 (laporan pengguna, tanpa log A5). G0 ditutup 2026-11-30 atas konfirmasi pengguna dengan blocker tercatat (jam/format presentasi, peer-review, presentasi 1 Desember lebih pendek dari roadmap); lihat PLANNING "Penutupan G0".

PR data A1 [#28](https://github.com/gunammr/hotelins/pull/28) telah merged ke `sprint-0`; hasilnya masuk `main` melalui PR #3. A2 menyetujui hasil manifest di head PR #3. PR #3 meminta review Turziiee, Kaa-n, cocokresna; approval A5 F1/F2 kemudian tercatat `DISMISSED` dan belum ada approval A5 lebih baru.
