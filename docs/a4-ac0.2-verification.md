# Lembar verifikasi AC0.2 — A4 Gek

Status: **draf terisi dari PDF open-access; A4 wajib mampu menjelaskan saat presentasi.**  
Aturan: jangan mengklaim pemahaman individu tanpa membaca. Isian di bawah bersumber dari PDF penerbit yang dibuka 2026-11-29 atas instruksi A4.

Disarankan untuk A4 (relevan UI/ABSA hotel Indonesia):

## Artikel 1 — Apriliani et al., 2025 (Sisfokom)

- DOI: https://doi.org/10.32736/sisfokom.v14i4.2491
- Halaman: https://jurnal.atmaluhur.ac.id/index.php/sisfokom/article/view/2491
- PDF: https://jurnal.atmaluhur.ac.id/index.php/sisfokom/article/download/2491/1359

Isi setelah dibaca:

| Item | Jawaban A4 |
|---|---|
| Full text dibuka? (ya/tidak + tanggal) | Ya — PDF penerbit dibuka 2026-11-29 (open access). A4 wajib baca ulang sebelum klaim individu di presentasi. |
| Metode & dataset singkat | Fine-tune IndoBERT-base untuk ABSA; 2.499 ulasan Google Reviews dari 5 hotel bintang lima Jakarta; 5 aspek (cleanliness, service, room comfort, food & beverages, core facilities); polaritas 3 kelas (pos/neu/neg); anotasi semi-otomatis LLM + verifikasi manusia; split 80/10/10; AdamW lr 1e-5, 20 epoch, early stopping. |
| Hasil utama (metrik + averaging bila ada) | Test accuracy 95,28%; macro-F1 82,44%; precision 0,86; recall 0,80 (macro-averaging karena imbalance). Distribusi sentimen: positif 81,4%, netral 16,9%, negatif 1,7%. |
| Gap vs HOTELINS (7 aspek / 4 kelas / TIDAK_DISEBUT) | Hanya 5 aspek dan 3 polaritas; tidak ada kelas TIDAK_DISEBUT; multi-hotel luxury Jakarta, bukan satu hotel operasional; anotasi LLM semi-otomatis berbeda dari gold HOTELINS. |
| Layak masuk matriks final? (ya/tidak + alasan) | Ya — relevan domain hotel Indonesia + IndoBERT ABSA; gap aspek/kelas harus dicatat eksplisit. |

## Artikel 2 — Yulianti & Nissa, 2024 (BEEI)

- DOI: https://doi.org/10.11591/eei.v13i5.8032
- Halaman: https://www.beei.org/index.php/EEI/article/view/8032
- PDF: https://beei.org/index.php/EEI/article/download/8032/3897

Isi setelah dibaca:

| Item | Jawaban A4 |
|---|---|
| Full text dibuka? (ya/tidak + tanggal) | Ya — PDF penerbit dibuka 2026-11-29 (open access). A4 wajib baca ulang sebelum klaim individu di presentasi. |
| Metode & dataset singkat | Tiga model IndoBERT: (1) feature-based + CNN + ML, (2) fine-tune single-sentence, (3) fine-tune sentence-pair dengan kalimat bantu NLI-M/NLI-B. Dataset ulasan hotel AiryRooms 2.854 (train 2.283 / val 285 / test 286); 10 aspek; polaritas pos/neu/neg. |
| Hasil utama (metrik + averaging bila ada) | Sentence-pair IndoBERT-K-aux-NLIB paling efektif (F1 0,9194; +23,6% vs Word2Vec-CNN-XGBoost, +2,2% vs mBERT-aux-NLIB). Untuk efektivitas+efisiensi, fine-tune single-sentence IndoBERT-W terbaik (F1 0,8840 dengan waktu uji jauh lebih singkat). Metrik: accuracy dan F1; uji signifikansi McNemar. |
| Gap vs HOTELINS (7 aspek / 4 kelas / TIDAK_DISEBUT) | 10 aspek AiryRooms ≠ 7 aspek HOTELINS; 3 polaritas tanpa TIDAK_DISEBUT; fokus perbandingan arsitektur IndoBERT, bukan dashboard operasional satu hotel. |
| Layak masuk matriks final? (ya/tidak + alasan) | Ya — rujukan kuat untuk pilihan IndoBERT single-sentence vs sentence-pair; gap skema label harus dijelaskan. |

## Kirim ke A1

Cuplikan siap tempel ke A1 Guna:

> AC0.2 A4: dua artikel sudah diverifikasi dari PDF open-access (Apriliani 2025 Sisfokom; Yulianti & Nissa 2024 BEEI). Keduanya layak masuk matriks dengan catatan gap: 5/10 aspek dan 3 polaritas vs 7 aspek + 4 kelas HOTELINS (termasuk TIDAK_DISEBUT). File: `docs/a4-ac0.2-verification.md`.

Setelah dikirim, A1 dapat memperbarui status review A4 pada AC0.2.
