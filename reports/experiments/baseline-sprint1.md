# M1.3 — TF-IDF dan Logistic Regression

Agung (A2), 29 November 2026. Kode baseline dan ringkasan agregat disimpan pada commit `ae55132`, environment training Linux pada `706e1d6`. Run menggunakan Intel Core i5-12500H, Python 3.12.16, satu thread OpenBLAS dan dua thread OpenMP. Konfigurasi dan versi library aktual tercantum di `baseline-validation.json`.

Fit vectorizer hanya pada 2.478 teks train. Pilih satu konfigurasi bersama untuk tujuh classifier pada 100 ulasan validation. Masing-masing dari dua jalur preprocessing mencoba 12 kombinasi n-gram, C dan class weight. Seluruh run memakai seed 42 dan mengubah peringatan konvergensi menjadi kegagalan. Jika skor sama, konfigurasi pertama pada grid dipertahankan.

| Preprocessing | Konfigurasi terbaik pada jalurnya | Mean macro-F1 validation |
|---|---|---:|
| NFKC, casefold, normalisasi whitespace/URL | unigram+bigrams, C=2, balanced | 0,536886 |
| Jalur utama dengan stopword removal dan stemming Sastrawi | unigram+bigrams, C=1, balanced | 0,541716 |

Konfigurasi kedua terpilih untuk baseline. Selisih skor 0,004831 berlaku pada validation dan seed ini. Skor tiap aspek, support dan confusion matrix tersedia di `baseline-validation.json`. Run pertama mengambil 737,34 detik termasuk preprocessing, grid dan penyimpanan artefak.

Setelah memasang `requirements/train.txt` dan memverifikasi split sesuai `docs/data-qa.md`, jalankan dari root dengan direktori output baru pada setiap run:

```text
python -m ml.train_baseline --config ml/configs/baseline.json --output artifacts/models/m13-run1
python -m ml.train_baseline --config ml/configs/baseline.json --output artifacts/models/m13-run2
```

Setiap direktori memuat vectorizer dan tujuh classifier, ringkasan agregat, serta matriks prediksi validation dalam urutan baris ekspor. File model dan prediksi per record bersifat lokal. Reload artefak run pertama menghasilkan prediksi identik pada seluruh 100 × 7 target. Transform dan prediksi batch setelah reload memerlukan 47,81 detik dalam proses CPU baru; proses mencatat peak RSS 140.296 KiB. Pengukuran mencakup preprocessing dengan cache stemmer awalnya kosong dan berlangsung bersamaan dengan run kedua. Benchmark deployment terpisah dijadwalkan pada M4.1.

Run kedua selesai dalam 747,93 detik dan peak RSS yang teramati dari VmHWM kernel adalah 201.444 KiB. Semua 24 skor validation, konfigurasi terpilih, serta seluruh confusion matrix identik. Matriks prediksi kedua run memiliki SHA-256 yang sama, `66c26678c7ed6f751398d11d6ed1073c532ed7e493601e326ba0195e3c80593b`. Serialisasi joblib memiliki checksum berbeda antar-run; reproduksibilitas dibuktikan untuk hasil prediksi dan metrik. Kandidat run pertama memakai checksum joblib `2d1503105b348e4fa3f189f7a0f46955aeada81c319f1386e309a408fed40139`.
