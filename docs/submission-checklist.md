# Checklist koordinasi AC0.1

Pemilik: Guna (A1). Reviewer: Gek (A4). Sprint 0. Status: sebagian, belum selesai.

## Repository

- [x] Remote `https://github.com/gunammr/hotelins.git` dapat dibaca pada 26 November 2026; branch `sprint-0` berhasil dipush pada 28 November 2026.
- [x] Workspace lokal terhubung pada branch `sprint-0` dan sinkron dengan `origin/sprint-0` pada 28 November 2026; CI push commit `32e940f` lulus (run #3).
- [ ] Branch dasar `main` tersedia di GitHub. Pemeriksaan 28 November 2026 masih tidak menemukan ref; `origin/HEAD` menunjuk `feature/M1.1-dataset-validation` pada `7033481`.
- [ ] Visibilitas private diverifikasi; akses baca Git saja belum membuktikan visibilitas.
- [ ] Empat username anggota tersedia dan undangan diterima.
- [ ] Aturan main: wajib PR, satu approval, larangan force push, dan check `test` wajib lulus.
- [ ] 24 issue induk dan subtugas diterbitkan; gunakan katalog lokal `docs/task-board.md`.
- [ ] Lima anggota berhasil clone dan membuka PR.

## Kalender dan akademik

- [ ] Tenggat pengumpulan dan jadwal presentasi dikonfirmasi.
- [ ] Template IEEE resmi dan format peer-review diperoleh.
- [ ] NIM pengumpul untuk nama ZIP dikonfirmasi.
- [ ] Lisensi, atribusi, dan izin distribusi dataset diverifikasi.
- [ ] Literatur minimal 10 artikel diverifikasi oleh anggota sejak sprint awal.
- [ ] Artikel ditulis anggota sesuai aturan RTM; bukti eksperimen/UAT tidak direkayasa.

## Langkah bootstrap remote

Repository memiliki branch fitur dan `sprint-0`, tetapi belum memiliki `main`; `origin/HEAD` masih menunjuk `feature/M1.1-dataset-validation`. Pemilik/admin membuat `main` dari baseline bersama `7033481`, bukan dari `sprint-0`, lalu mengatur default branch dan proteksi sesuai RULES. Setelah itu buat PR integrasi `sprint-0` ke `main` dan minta review pemilik tiap modul; jangan push langsung ke `main` atau menggabungkan PR duplikat.

Belum dilakukan: pembuatan branch/default `main`, proteksi branch, issue online, undangan/akses anggota, kalender dan template resmi. CI hijau pada push `sprint-0` belum menjadi CI PR ke `main`. Urutan dan DoD penutupan dirinci di bagian Sprint 0 pada `PLANNING.md`. Jangan mencatat kegiatan selesai tanpa bukti GitHub atau konfirmasi resmi.
