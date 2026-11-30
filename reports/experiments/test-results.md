# M5 — Evaluasi akhir pada test gold

Kandidat dibekukan sebelum inferensi pada tag m4.2-freeze-indobert-m23 (b0844f6). Split dibaca melalui load_split dengan verifikasi hash manifest. Kedua loader menjalankan predict pada 400 ulasan yang sama di container CPU, kemudian evaluate_predictions menghitung metrik empat kelas. Prediksi per ulasan tersimpan privat di artifacts/models/m5-*-predictions.json.

| Aspek | Baseline | IndoBERT |
|---|---:|---:|
| LOKASI | 0.4678 | 0.4280 |
| KEBERSIHAN | 0.5720 | 0.5593 |
| PELAYANAN | 0.5829 | 0.6423 |
| KAMAR_FASILITAS | 0.6644 | 0.6206 |
| HARGA | 0.6012 | 0.7211 |
| MAKANAN_MINUMAN | 0.5791 | 0.5994 |
| FASILITAS_PENDUKUNG | 0.4909 | 0.5832 |
| Mean | 0,5655 | 0,5934 |

## Analisis kesalahan

- baseline-v1: kesalahan terbanyak pada satu sel matriks adalah FASILITAS_PENDUKUNG, label gold TIDAK_DISEBUT diprediksi NEGATIF sebanyak 37 kali.
- indobert-m23: kesalahan terbanyak pada satu sel matriks adalah KEBERSIHAN, label gold NEGATIF diprediksi TIDAK_DISEBUT sebanyak 48 kali.

Pasangan aspek/kelas tanpa contoh gold: KEBERSIHAN/NETRAL. F1 dihitung dengan empat kelas eksplisit dan zero_division=0. Kinerja pada kelas tanpa contoh tidak dapat disimpulkan. Hasil berasal dari satu split dan satu seed; keputusan deployment tetap mengikuti freeze.

[Support, precision, recall, F1 dan 14 confusion matrix](test-results.json). Baris matriks adalah gold dan kolom adalah prediksi mengikuti class_order.
