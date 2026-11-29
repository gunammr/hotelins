# Handoff A1 untuk penutupan G0

Pembaruan 28 November 2026. Branch kerja `feature/M1.1-final-manifest` berasal dari
integrasi `sprint-0` pada b1e51ed, dan akan diajukan kembali ke sprint-0 melalui PR.
PR integrasi [#3](https://github.com/gunammr/hotelins/pull/3) tetap satu jalur menuju main.

## Reviewer A2: Turziiee

- Periksa enum F2, exclusions 1327/2039, hash sumber dan output di `data/manifests/v1.json`.
- Reproduksi perintah dalam `docs/data-qa.md` menggunakan raw resmi secara lokal.
- Konfirmasi ketujuh target sesuai Aspect/Polarity; gold tidak dibuang atau dijadikan tuning.
- Catat approval pada commit/hash manifest yang diperiksa. Status exported_pending_review dan training_ready=false tidak boleh diedit manual untuk melewati review.

## Reviewer A4

Periksa checklist AC0.1, issue online, status collaborator dan bukti koordinasi.
Main sudah default/protected; raw dan processed tidak ada di Git. Kalender, template,
NIM pengumpul dan private repository masih pending.

## Integrasi

Setelah PR A1 disetujui, merge ke sprint-0 tanpa force-push; PR #3 otomatis mencakup
commit tersebut dan harus menjalankan CI ulang. Review modul terkait tetap diperlukan.
PR #1/#2 ditutup sebagai superseded hanya setelah perubahan dan approval tercakup.
Runtime Docker dua laptop milik A5 dan uji UI milik A4/A3 masih terbuka.
Jangan mengganti sprint aktif atau menutup G0 hanya karena CI hijau.
