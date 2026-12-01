# Brief A1 Guna — QA dataset dan uji metrik

**Jawaban singkat:** ya. Menurut [PLANNING.md](../PLANNING.md) dan [RULES.md](../RULES.md), lima berkas di bawah berada pada scope **A1 Guna**: M1.1 (validasi data dan manifest), M1.2 (laporan kualitas data), serta M3.2 (tes metrik independen). Guna memeriksa **data dan kebenaran perhitungan**. Pelatihan baseline/IndoBERT dan implementasi evaluator adalah tugas A2 Turah/Agung. Catatan [kontribusi](contributions.md) membedakan pemilik tugas dari pelaksana/coding agent; kepemilikan file tidak berarti setiap baris diketik sendiri oleh satu orang.

## Alur lima berkas

`Datasets/*.jsonl` (sumber asli) → [ml/data.py](../ml/data.py) (validasi dan rencana pembersihan) → [data/manifests/v1.json](../data/manifests/v1.json) (jejak sumber, pengecualian, hash output) + `data/processed/*.jsonl` (hasil lokal, tidak di-Git) → [reports/data-quality.md](../reports/data-quality.md) (ringkasan untuk manusia). [test_data.py](../ml/tests/test_data.py) menguji jalur QA ini. [test_metrics.py](../ml/tests/test_metrics.py) berada pada jalur terpisah: ia mengecek hasil hitung evaluator A2 terhadap angka contoh yang dihitung manual.

## 1. `ml/data.py` — pemeriksaan dan ekspor dataset

**Peran file:** membaca tiga split `train_silver.jsonl`, `val_gold.jsonl`, `test_gold.jsonl`; memvalidasi record; menentukan baris train yang dikeluarkan karena duplikasi/leakage; menulis manifest dan, bila diminta, ekspor lokal berisi tujuh target per ulasan. Raw dan kedua split gold tidak diubah. `SPLITS` menentukan nama tiga file; `EXPECTED_COUNTS` menyimpan jumlah awal yang diharapkan: 2.480/100/400.

| Fungsi | Apa yang dilakukan, dengan bahasa sederhana |
|---|---|
| `sha256(path)` | Menghitung sidik jari SHA-256 **berdasarkan byte file**. Dipakai untuk mendeteksi perubahan pada dataset sumber dan output. |
| `normalize(text)` | Membuat kunci pembanding teks: Unicode NFKC, huruf kecil melalui `casefold`, spasi dirapikan. Negasi dan tanda baca **tetap ada**. Fungsi ini untuk mendeteksi duplikasi/leakage, bukan mengganti teks asli yang disimpan. |
| `read_contract(path)` | Memastikan `RULES.md` dapat dibaca untuk provenance, lalu mengambil tujuh aspek dan tiga polaritas sumber dari enum [ml/schema.py](../ml/schema.py). `TIDAK_DISEBUT` tidak diterima sebagai label eksplisit dari sumber karena ditambahkan saat ekspor bila aspek absen. |
| `text_hash(path)` | Menghitung hash teks UTF-8 untuk fingerprint kode/kontrak. Berbeda dari `sha256`, yang meng-hash byte file mentah. |
| `load_rows(path, aspects, polarities)` | Membaca JSONL baris demi baris dan menolak JSON rusak, `review_id` berulang dalam file, tipe/isi field salah, rating di luar 1–5, aspek asing/berulang, atau polaritas sumber tak sah. `labels=[]` tetap valid. Hasilnya list record yang sudah lolos validasi bentuk. |
| `clean_plan(splits)` | Membandingkan teks train dengan validation/test gold menggunakan `normalize`. Gold diberi prioritas: train yang overlap dikeluarkan; duplikat di train mempertahankan `review_id` terkecil. Mengembalikan ID train yang dipakai, alasan pengecualian, dan konflik antargold. Fungsi ini membuat **rencana**, tidak mengedit raw. |
| `audit(raw_dir, rules)` | Menjalankan pemeriksaan utama untuk ketiga split: hash sebelum/sesudah baca, jumlah record, `verified` pada gold, dan `clean_plan`. Menghasilkan laporan/manifest draft beserta `issues`; `training_ready` selalu `false` karena QA sendiri bukan persetujuan training. |
| `prepare_outputs(report, raw_dir, rules)` | Jika QA tidak punya `issues`, membangun `train.jsonl`, `val.jsonl`, `test.jsonl` dalam memori. Hanya train yang difilter; teks asli dan semua gold tetap. Label yang tidak ada diperluas menjadi `TIDAK_DISEBUT`, sehingga setiap record punya tujuh integer `targets`. Menambahkan hash/jumlah output ke report dan mengubah status menjadi `exported_pending_review`, tetap bukan approval training. |
| `verify_manifest(manifest, raw_dir, rules, out_dir)` | Mengulang audit dan, jika folder output diberikan, membandingkan byte hasil ekspor dengan output yang ada. Manifest lama atau yang diubah akan ditolak. Fungsi ini membaca dan membandingkan; tidak menulis ulang manifest. |
| `main(argv)` | Pintu masuk perintah `python -m ml.data`: membaca argumen, mencegah manifest/output menimpa raw atau `RULES.md`, menjalankan audit/ekspor atau verifikasi, mencetak ringkasan, dan mengembalikan exit code `0` saat QA berhasil atau `1` saat gagal. `--verify-manifest` adalah mode pemeriksaan tanpa tulis. |

**Contoh hasil nyata:** manifest saat ini mencatat 2.480 train awal menjadi **2.478** output. Train `1327` dikeluarkan sebagai duplikat `1265`; train `2039` dikeluarkan karena teksnya overlap dengan test `1047`. Validation tetap **100**, test tetap **400**. Lihat [manifest](../data/manifests/v1.json) dan [laporan QA](../reports/data-quality.md); jangan menyebut dua baris itu sebagai data gold yang dihapus.

## 2. `ml/tests/test_data.py` — 14 tes untuk jalur QA

**Peran file:** membuat dataset kecil di folder sementara lalu memastikan `ml/data.py` menerima input yang benar dan menolak input berbahaya/salah. Fixture buatan tes bukan ulasan produksi atau hasil penelitian. Kelas `DatasetTests` mengelompokkan tes; `make_sources(folder)` adalah helper yang menulis tiga JSONL kecil untuk tiap skenario.

| Metode tes/helper | Yang dibuktikan |
|---|---|
| `test_export_is_deterministic_and_verification_rejects_tampering` | Input sama menghasilkan byte manifest/output sama; tujuh target dibuat dengan benar; perubahan output terdeteksi tanpa menimpa file; raw tetap utuh. |
| `test_export_filters_train_only_and_rejects_gold_conflicts` | Duplikat/overlap dikeluarkan hanya dari train; konflik pada gold menyebabkan ekspor ditolak. |
| `test_export_rejects_raw_directory` | Folder output tidak boleh berada di dalam folder dataset raw. |
| `make_sources` | Menyediakan tiga sumber kecil yang valid agar tiap tes terisolasi dari dataset asli. Ini helper, bukan tes tersendiri. |
| `test_manifest_detects_source_and_plan_changes` | Manifest yang ID rencananya diubah atau sumbernya berganti tidak lolos `verify_manifest`. |
| `test_count_mismatch_fails_cli_and_cannot_authorize_training` | Jumlah split yang meleset memberi exit code gagal, menulis `issues`, dan tidak mengubah `training_ready` menjadi `true`. |
| `test_invalid_json_and_utf8_fail_without_manifest` | JSON rusak atau byte bukan UTF-8 ditolak sebelum manifest dibuat. |
| `test_repository_contract_can_be_read` | Kontrak repo terbaca dan berisi tujuh aspek serta polaritas sumber yang benar. |
| `test_normalization_preserves_negation_and_punctuation` | “bagus” berbeda dari “tidak bagus” dan “bagus!”; normalisasi tidak membuang makna penting. |
| `test_load_rows_preserves_unicode_line_separator_inside_record` | Pemisah baris Unicode di dalam teks ulasan tidak merusak satu record JSONL. |
| `test_gold_priority_and_lowest_id` | Gold menang atas train yang sama, dan duplikat train mempertahankan ID terkecil. |
| `test_gold_conflict_is_reported_without_editing_gold` | Duplikasi antargold dilaporkan, tetapi validation/test tidak diubah diam-diam. |
| `test_schema_rejects_invalid_records_and_accepts_empty_labels` | Rating boolean, teks kosong, `verified` salah tipe, label rusak/asing/berulang ditolak; `labels=[]` diterima. |
| `test_cannot_write_manifest_into_raw` | Path manifest tidak boleh menimpa file sumber. |
| `test_missing_source_returns_failure` | Sumber/kontrak yang hilang menghasilkan kegagalan jelas. |

## 3. `data/manifests/v1.json` — jejak audit yang dapat diverifikasi

**Peran file:** data JSON hasil QA, **bukan fungsi dan bukan model**. `sources` menyimpan nama, ukuran, jumlah, dan SHA-256 tiga file raw. `plan` menyimpan `retained_train_ids`, dua `exclusions` beserta alasannya, dan konflik gold. `outputs` menyimpan jumlah, ukuran, dan hash tiga file processed. `aspect_order`, `polarity_ids`, hash kontrak/aturan, serta `generator_sha256` membantu mengecek apakah ekspor sesuai kode dan kontrak yang dipakai. `issues` saat ini kosong.

Status manifest adalah `exported_pending_review` dan `training_ready=false`. **Ini status snapshot QA**, bukan bukti bahwa model belum pernah dilatih: [PLANNING.md](../PLANNING.md) kemudian mencatat eksperimen A2 selesai. Jangan mengubah flag hanya untuk menyamakan narasi; bila status artefak perlu diperbarui, lakukan lewat proses review dan regenerasi yang benar. Raw dan processed dataset tidak disimpan di Git.

## 4. `reports/data-quality.md` — hasil QA yang bisa dibaca manusia

**Peran file:** menjelaskan hasil dari manifest dalam bentuk tabel dan catatan, bukan menjalankan kode. Bagian “Cakupan dan reproduksibilitas” mencatat command serta hash; “Ringkasan split” menunjukkan 2.478/100/400; “Distribusi target empat kelas” menunjukkan jumlah tiap polaritas untuk tujuh aspek dan tiga split; “Missing values dan duplikasi” menjelaskan `labels=[]`, dua train exclusion, serta batas pemeriksaan near-duplicate; “Atribusi, lisensi, dan batas” menyatakan raw review tidak otomatis boleh didistribusikan.

Kalimat “G0 belum ditutup” dan “menunggu review A2” di laporan adalah **catatan historis ketika laporan ditulis 29 November 2026**. Status sprint/gate terbaru harus dilihat di [PLANNING.md](../PLANNING.md), bukan disimpulkan dari kalimat lama dalam laporan QA. Laporan ini tidak menilai akurasi model atau mutu anotasi secara manual.

## 5. `ml/tests/test_metrics.py` — oracle metrik independen

**Peran file:** memeriksa cara hitung evaluator [ml/evaluate.py](../ml/evaluate.py) milik A2 memakai contoh kecil yang jawabannya sudah dihitung manual. Ini **bukan** tes akurasi IndoBERT/baseline pada dataset penelitian.

`LABELS` menetapkan empat ID kelas eksplisit `(0, 1, 2, 3)`. Helper `evaluate_repeated_aspect_labels(y_true, y_pred)` membentuk fixture tujuh aspek dari daftar kelas sederhana, memanggil evaluator, lalu mengembalikan laporannya. Kelas `MetricOracleTests` memeriksa rumus langsung memakai scikit-learn dan angka manual; `EvaluatorIntegrationTests` memeriksa apakah evaluator A2 memberikan angka/struktur yang sama.

| Metode tes | Yang dibuktikan |
|---|---|
| `test_four_label_metrics_match_manual_values` | Precision, recall, F1, support, confusion matrix 4×4, dan macro-F1 empat kelas cocok dengan pecahan yang dihitung manual. |
| `test_empty_source_labels_are_scored_as_not_mentioned` | `labels=[]` menjadi kelas `TIDAK_DISEBUT`, bukan `NETRAL`; satu contoh benar menghasilkan macro-F1 **0,25** karena tiga kelas lain tetap dihitung nol. |
| `test_zero_support_class_stays_in_four_label_macro` | Kelas yang tidak punya contoh gold tetap masuk rata-rata empat kelas dengan F1 nol, tidak dihilangkan agar skor terlihat lebih tinggi. |
| `test_evaluator_matches_four_class_manual_oracle_for_seven_aspects` | Output evaluator A2 untuk tujuh aspek mempunyai class order, support, angka per kelas, confusion matrix, macro-F1 per aspek, dan mean yang cocok dengan oracle. |
| `test_evaluator_keeps_not_mentioned_and_zero_support_classes_explicit` | Integrasi evaluator tetap menampilkan `TIDAK_DISEBUT` dan penanda `zero_support` secara eksplisit. |
| `test_validation_loader_rejects_checksum_mismatch` | Loader validation menerima data dengan hash cocok dan menolak file yang diubah, sehingga evaluasi tidak diam-diam memakai split berbeda. |

## Cara menjelaskannya saat ditanya

> “Bagian saya memastikan data yang masuk ke eksperimen sah dan bisa dilacak. Saya memvalidasi schema dan jumlah split, membuang hanya dua train yang duplikat atau bocor ke gold, lalu mencatat hash dan alasan pengecualiannya dalam manifest. Saya juga membuat tes metrik dengan jawaban manual agar evaluator model menghitung empat kelas dan tujuh aspek secara benar. Saya tidak melatih atau men-tuning model; itu bagian Turah.”

Untuk mengulang **tes unit** tanpa mengubah data, gunakan container worker yang sudah memiliki dependensi ML:

```powershell
docker compose -f compose.yaml -f compose.dev.yaml exec -T worker python -m unittest ml.tests.test_data ml.tests.test_metrics
```

Perintah itu menghasilkan **20 tes lulus** pada pemeriksaan lokal 1 Desember 2026; pesan `QA gagal` di tengah output adalah kasus negatif yang memang sengaja diuji. Verifikasi manifest terhadap dataset asli adalah langkah terpisah: lihat command historis di [laporan kualitas data](../reports/data-quality.md). Ia membutuhkan ketiga file raw dan output processed yang cocok **di environment yang menjalankan command**. Pada pemeriksaan saat brief ini dibuat, worker tidak memiliki mount `Datasets/`, sedangkan checkout Windows tidak memiliki Python/`.venv`; karena itu verifikasi manifest tidak diklaim berhasil diulang. Tes unit dan verifikasi manifest bukan training, UAT, atau pengukuran akurasi model.
