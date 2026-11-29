# M2.2 — Uji awal IndoBERT

Pada 29 November 2026, satu langkah AdamW selesai pada 16 ulasan train dengan seed 42, microbatch 2 dan akumulasi gradien. Command `python -m ml.train_indobert --config ml/configs/indobert.json --device cpu` menghasilkan exit 0. Konfigurasi mencatat revisi checkpoint, identitas tokenizer, dan SHA-256 bobot yang diperiksa sebelum dimuat. Loader membaca dari folder lokal.

Environment menggunakan Python 3.12.16, Torch 2.7.1+cpu, Transformers 4.52.4 pada Intel i5-12500H di container Linux x86_64. Mean training loss satu langkah sebesar 1,506597. Pengukuran 34,53 detik mencakup verifikasi checksum, tokenisasi, pemuatan model, dan update optimizer. Output memiliki tujuh head dan empat kelas per head.

| Split | Teks lebih panjang dari 256 token | Jumlah teks | Persentase |
|---|---:|---:|---:|
| Train | 80 | 2478 | 3,23% |
| Validation | 2 | 100 | 2,00% |
| Test | 14 | 400 | 3,50% |

Pemeriksaan panjang menghitung token termasuk token khusus. Split test hanya digunakan untuk menghitung panjang input sesuai M2.2. Smoke run memakai learning rate 2e-5 dan konfigurasi tetap. Evaluasi kualitas IndoBERT serta seleksi checkpoint berada pada M2.3.

Untuk mereproduksi, pasang environment Linux x86_64 Python 3.12 dari `requirements/train.txt`, ekspor dan verifikasi split menurut `docs/data-qa.md`. Unduh `config.json`, `vocab.txt`, `special_tokens_map.json`, `tokenizer_config.json` dan `pytorch_model.bin` dari revisi `c2cd0b51ddce6580eb35263b39b0a1e5fb0a39e2` milik `indobenchmark/indobert-base-p1`. Berikan direktori unduhan lewat `--checkpoint-dir`. SHA-256 manifest lokal pada run ini adalah `7b627a8cdc62992793adcd02856df5467709a2eb8f6cfd2942215864443a035e`.
