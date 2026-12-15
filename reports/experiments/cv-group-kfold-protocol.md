# Revisi dosen: CV per hotel dan analisis salah klasifikasi

## Status dan cara membaca hasil

CV ini memakai `StratifiedGroupKFold` lima fold (`seed=42`). Satu grup adalah nama hotel setelah normalisasi Unicode, huruf kecil, dan spasi. Strata pembagian adalah sumber label (`silver`/`gold`) ditambah rating 1–5. Pada setiap fold, TF-IDF dan tujuh kepala Logistic Regression dilatih ulang hanya pada baris **silver** dari grup train; metrik dihitung hanya pada baris **gold** dari grup eval. Gold dari grup train dan silver dari grup eval tidak dipakai pada fold itu. Seluruh 500 ulasan gold dievaluasi tepat satu kali. Hotel train dan hotel eval tidak beririsan pada kelima fold.

Konfigurasi baseline dan IndoBERT sudah dipilih sebelumnya dengan 100 validation gold. Karena CV ini juga mencakup validation gold, hasilnya adalah pemeriksaan tambahan setelah pemilihan konfigurasi, **bukan** estimasi independen untuk tuning atau memilih ulang model. `test` tetap dipakai sesuai revisi dosen, tanpa mengubah hasil eksperimen dan keputusan model yang telah dibekukan.

Hasil baseline nyata ada di [laporan ringkas](cv_group_kfold_baseline.md) dan [JSON per fold](cv_group_kfold_baseline.json): mean macro-F1 antar fold **0,5532 ± 0,0175** (simpangan baku sampel). Itu berbeda dari metrik test model final karena tiap fold hanya melatih sekitar 80% silver dan mengevaluasi kelompok hotel yang berbeda.

## Provenance data dan reproduksi

Processed split bernama `train.jsonl`, `val.jsonl`, dan `test.jsonl` di `data/processed/v1/`. Kolom hotel dan rating diambil dari `Datasets/train_silver.jsonl`, `val_gold.jsonl`, dan `test_gold.jsonl` menggunakan `review_id` setelah manifest diverifikasi; keduanya **bukan fitur model**. Ada 2.478 silver train, 100 validation gold, dan 400 test gold. Perbandingan dengan manifest terlacak menunjukkan hash ketiga output processed tetap identik; hash `RULES.md` berubah dari `a9d55029...` menjadi `dbfb8d06...`. Karena itu manifest baru dibuat secara lokal di `artifacts/cv/manifest-v1-current-rules.json`, tanpa menimpa manifest historis atau data. Hash manifest run: `9b5de8ef1d2f92d0d34f0b789743b3b8ee6732b6ec1ea29bb386f67ab6d21de2`.

Jalankan dari root repo dalam environment training yang berisi dependency proyek. Buat manifest lokal saat `RULES.md` berubah, lalu verifikasi processed bytes sebelum CV:

```powershell
python -m ml.data --manifest artifacts/cv/manifest-v1-current-rules.json
python -m ml.data --manifest artifacts/cv/manifest-v1-current-rules.json --out-dir data/processed/v1 --verify-manifest
python -m ml.cv_group_kfold --model baseline --jobs 5 --device cpu --manifest artifacts/cv/manifest-v1-current-rules.json
python -m ml.cv_group_kfold --model baseline --jobs 5 --device cpu --resume --manifest artifacts/cv/manifest-v1-current-rules.json
```

Run lokal ini memakai Python 3.12.12, scikit-learn 1.9.1, NumPy 2.5.5, SciPy 1.18.1, joblib 1.6.0, dan Sastrawi 1.0.1. CLI menyimpan `fold-N.json` secara atomik di `artifacts/cv/baseline/` dan melewati kelima fold pada run ulang setelah identitas data/konfigurasi dicocokkan. Preprocessing deterministik boleh di-cache bersama, tetapi TF-IDF tetap di-*fit* terpisah pada silver train tiap fold. Cache, checkpoint, dan teks ulasan per baris tidak masuk Git.

## IndoBERT dan checkpoint

`ml/cv_group_kfold.py` menerima `--model indobert --device cuda --jobs 1 --resume` serta `--checkpoint-dir`. Setiap fold dimulai dari checkpoint **indobert-base-p1 awal** yang diverifikasi oleh `ml.train_indobert.verify_checkpoint`, bukan dari `indobert-m23` yang sudah dilatih pada seluruh silver. Setelah tiap epoch, `artifacts/cv/indobert/fold-N/epoch-N.pt` menyimpan model, optimizer, scheduler, epoch, dan RNG untuk melanjutkan training. `ml/indobert_grid.py` juga menerima `--resume` dan menyimpan checkpoint tiap epoch di `artifacts/cv/indobert_grid/` tanpa mengubah bundle model final yang sudah ada.

Contoh saat checkpoint awal dan GPU tersedia:

```powershell
python -m ml.cv_group_kfold --model indobert --jobs 1 --device cuda --manifest artifacts/cv/manifest-v1-current-rules.json --checkpoint-dir artifacts/models/upstream-indobert-c2cd0b5
python -m ml.cv_group_kfold --model indobert --jobs 1 --device cuda --resume --manifest artifacts/cv/manifest-v1-current-rules.json --checkpoint-dir artifacts/models/upstream-indobert-c2cd0b5
```

CV IndoBERT belum lengkap. Checkpoint upstream cocok dengan revisi yang dipin dan lolos `verify_checkpoint`. Run CPU lokal menyelesaikan fold 1 dan 2, lalu dihentikan untuk serah terima setelah checkpoint epoch 1 di fold 3 tersimpan. Laporan agregat baru dapat ditulis setelah kelima fold selesai.

## Salah klasifikasi dua model

`ml/export_misclassifications.py` menulis satu baris per pasangan ulasan-aspek test: `review_id`, `text`, `aspect`, `gold`, `baseline_pred`, `indobert_pred`. Ringkasan JSON menghitung `only_baseline_wrong`, `only_indobert_wrong`, `both_wrong`, dan `both_correct`, termasuk rincian per aspek. Skrip memakai bundle final tepercaya melalui `ml.inference.load_predictor`; CSV berisi teks test privat dan disimpan di `artifacts/cv/` yang diabaikan Git.

```powershell
python -m ml.export_misclassifications --manifest artifacts/cv/manifest-v1-current-rules.json --baseline-dir artifacts/models/baseline-v1 --indobert-dir artifacts/models/indobert-m23
```

Ekspor dari kedua bundle final masih menunggu `baseline-v1/manifest.json` dan `baseline-v1/baseline.joblib`. Branch [M1.4 Turziiee](https://github.com/gunammr/hotelins/tree/feature/M1.4-baseline-bundle) menunjuk ke ZIP di folder privat tim. Folder `selected/` berisi salinan checkpoint `indobert-m23` dengan hash bobot dan `experiment.json` yang sama.

## Verifikasi ulang performa

Baseline dilatih ulang pada 2.478 ulasan silver dengan konfigurasi M1.3 yang sudah dipilih. Bundle `indobert-m23` lokal dijalankan pada CPU setelah checksum bobot dan konfigurasi diperiksa. Hash data gold cocok dengan manifest eksperimen awal. Skor empat kelas per aspek diperiksa silang dengan scikit-learn.

| Model yang dijalankan | Validation gold (100) | Test gold (400) | Confusion matrix test yang cocok dengan laporan M5 |
|---|---:|---:|---:|
| Baseline hasil pelatihan ulang | 0,541716 | 0,565466 | 7/7 |
| Bundle `indobert-m23` | 0,603769 | 0,593406 | 7/7 |

Confusion matrix validation baseline juga cocok 7/7. CV baseline dilatih ulang pada kelima fold dan setiap skor keseluruhan serta per aspek identik dengan laporan CV, termasuk rata-rata **0,553230 ± 0,017535**. Verifikasi ini mengulang evaluasi pada split yang sama. Kecocokan confusion matrix membuktikan angka agregat dapat direproduksi, sedangkan verifikasi prediksi per ulasan dari bundle baseline asli masih memerlukan artefak tersebut.

Run lokal `python -m artifacts.cv.verify_frozen_performance` menyimpan metrik dan matriks di `artifacts/cv/m5-performance-verification.json`. CSV privat `artifacts/cv/misclassifications-baseline-refit-vs-indobert.csv` memakai baseline hasil pelatihan ulang. Dari 2.800 pasangan ulasan dan aspek, 280 hanya salah di baseline, 159 hanya salah di IndoBERT, 275 salah di keduanya, dan 2.086 benar di keduanya. Rincian per aspek ada di file `.summary.json` dengan nama dasar yang sama.
