# Matriks literatur HOTELINS — draf verifikasi AC0.2

Status per 2026-11-29: **draf parsial**. Metadata bibliografis dan abstrak/sumber penerbit untuk 10 kandidat jurnal yang langsung relevan telah diperiksa. Ini belum membuktikan setiap paper sudah dibaca penuh oleh anggota, belum merupakan persetujuan reviewer A4, dan belum menyatakan seluruh sumber memenuhi kriteria kredibilitas dosen. Indeksasi/peringkat jurnal tidak diperiksa.

Rincian dataset atau keterbatasan yang tidak tercantum pada halaman penerbit/abstrak ditandai sebagai **perlu konfirmasi full text**. Ringkasan awal dari CSV Consensus bukan pengganti pemeriksaan tabel/halaman artikel oleh anggota.

## Kandidat utama: hotel, pariwisata, dan ABSA Indonesia

### 1. IndoBERT untuk ulasan hotel bintang lima Indonesia (2025)

- **Rujukan:** Sinta Apriliani, Adhitia Erfina, dan Cecep Warman, “Fine-Tuned IndoBERT for Aspect-Based Sentiment Analysis of Indonesian Five-Star Hotel Reviews,” *Jurnal Sisfokom*, 14(4), 437–445 (2025). [DOI](https://doi.org/10.32736/sisfokom.v14i4.2491) · [halaman penerbit](https://jurnal.atmaluhur.ac.id/index.php/sisfokom/article/view/2491).
- **Metode dan data:** fine-tuning IndoBERT-base pada 2.499 ulasan dari lima hotel mewah di Jakarta; lima aspek layanan.
- **Hasil:** akurasi 95,28% dan macro-F1 82,44%; distribusi yang dilaporkan didominasi positif (81,4%), diikuti netral (16,9%) dan negatif (1,7%).
- **Keterbatasan / gap:** abstrak menyoroti sangat sedikit contoh negatif. Lima aspek dan tiga polaritas yang dilaporkan belum langsung sepadan dengan tujuh aspek dan empat kelas HOTELINS.
- **Pemeriksaan:** metadata dan abstrak penerbit diperiksa; bacaan full text oleh anggota masih diperlukan.

### 2. IndoBERT fine-tuned dan HoASA (2025)

- **Rujukan:** Thania Aprilah, De Rosal Ignatius Moses Setiadi, dan Wise Herowati, “Enhancing Aspect-Based Sentiment Analysis via Hugging Face Fine-Tuned IndoBERT,” *Journal of Applied Informatics and Computing*, 9(6), 3821–3830 (2025). [DOI](https://doi.org/10.30871/jaic.v9i6.11409) · [halaman penerbit](https://jurnal.polibatam.ac.id/index.php/JAIC/article/view/11409).
- **Metode dan data:** IndoBERT fine-tuned dibandingkan dengan TF-IDF dan embedding Sentence-BERT; eksperimen menggunakan HoASA dan random oversampling pada level teks. Ukuran dataset tidak disebut pada abstrak yang diperiksa.
- **Hasil:** abstrak melaporkan akurasi global 97% dan macro-F1 0,92.
- **Keterbatasan / gap:** abstrak menyebut aspek “bau” dan “general” lebih sulit diprediksi. Rincian split, support per kelas, dan kesesuaian arti label dengan `TIDAK_DISEBUT` perlu dicek di full text.
- **Pemeriksaan:** metadata, DOI, dan abstrak/rekaman penerbit diperiksa; full text dan bacaan anggota masih diperlukan.

### 3. IndoBERT untuk konten perjalanan buatan pengguna Indonesia (2025)

- **Rujukan:** Rifki Indra Perwira, Vynska Amalia Permadi, Dian Indri Purnamasari, dan Riza Prapascatama Agusdin, “Domain-Specific Fine-Tuning of IndoBERT for Aspect-Based Sentiment Analysis in Indonesian Travel User-Generated Content,” *Journal of Information Systems Engineering and Business Intelligence*, 11(1), 30–40 (2025). [DOI](https://doi.org/10.20473/jisebi.11.1.30-40) · [halaman penerbit](https://e-journal.unair.ac.id/JISEBI/article/view/63660).
- **Metode dan data:** fine-tuning IndoBERT untuk ulasan Google Reviews; abstrak menyebut 20.000 ulasan dari 20 destinasi wisata di Yogyakarta dan Jawa Tengah. Konfigurasi pembekuan layer dibandingkan.
- **Hasil:** konfigurasi terbaik melaporkan validation loss 0,324; F1 deteksi aspek sekitar 0,85; akurasi klasifikasi sentimen keseluruhan 0,84. Tabel yang dirangkum pada CSV melaporkan F1 netral 0,81.
- **Keterbatasan / gap:** abstrak mengidentifikasi kesulitan membedakan netral dari negatif dan menangani aspek/sentimen campuran. Domain multi-destinasi berbeda dari analisis satu hotel; pastikan tugas prediksinya sebanding dengan target HOTELINS.
- **Pemeriksaan:** metadata dan abstrak/sumber penerbit diperiksa; rincian tabel dan pembacaan full text oleh anggota masih diperlukan.

### 4. Strategi IndoBERT kalimat tunggal dan pasangan kalimat (2024)

- **Rujukan:** Evi Yulianti dan Nuzulul Khairu Nissa, “ABSA of Indonesian customer reviews using IndoBERT: single-sentence and sentence-pair classification approaches,” *Bulletin of Electrical Engineering and Informatics*, 13(5) (2024). [DOI](https://doi.org/10.11591/eei.v13i5.8032) · [halaman penerbit](https://www.beei.org/index.php/EEI/article/view/8032).
- **Metode dan data:** membandingkan IndoBERT feature-based, fine-tuning klasifikasi kalimat tunggal, dan fine-tuning sentence-pair dengan kalimat bantu. Dataset adalah ulasan hotel Indonesia; asal AiryRooms pada ringkasan CSV perlu dikonfirmasi di full text.
- **Hasil:** abstrak menyatakan model sentence-pair meningkatkan F1 sebesar 23,6% atas baseline Word2Vec-CNN-XGBoost dan 2,2% atas mBERT-aux-NLIB. Untuk efektivitas sekaligus efisiensi, model fine-tuning kalimat tunggal dinyatakan terbaik.
- **Keterbatasan / gap:** abstrak tidak menjelaskan konvensi averaging, support tiap kelas, atau split data; jangan membandingkan angka peningkatan ini langsung dengan skor HOTELINS tanpa pemeriksaan tabel dan protokol.
- **Pemeriksaan:** halaman penerbit dan abstrak diperiksa; PDF tersedia di penerbit, tetapi verifikasi tabel dan bacaan anggota masih diperlukan.

### 5. Deep learning untuk ABSA ulasan hotel Indonesia (2021)

- **Rujukan:** Siwi Cahyaningtyas, Dhomas Hatta Fudholi, dan Ahmad Fathan Hidayatullah, “Deep Learning for Aspect-Based Sentiment Analysis on Indonesian Hotels Reviews,” *Kinetik*, 6(3) (2021). [DOI](https://doi.org/10.22219/kinetik.v6i3.1300) · [halaman penerbit](https://kinetik.umm.ac.id/index.php/kinetik/article/view/1300).
- **Metode dan data:** membandingkan delapan arsitektur deep learning untuk ulasan hotel berbahasa Indonesia. Abstrak mencantumkan enam kelas aspek dan dua kelas polaritas sentimen.
- **Hasil:** LSTM mendapat akurasi 0,926 untuk klasifikasi aspek; klasifikasi sentimen per aspek mengungguli klasifikasi sentimen gabungan dan CNN mencapai akurasi rata-rata 0,904.
- **Keterbatasan / gap:** dua kelas polaritas dan enam kelas aspek berbeda dari empat kelas dan tujuh aspek HOTELINS. Sumber OTA serta ukuran dataset pada ringkasan CSV perlu dikonfirmasi di full text.
- **Pemeriksaan:** metadata dan abstrak penerbit diperiksa; full text dan bacaan anggota masih diperlukan.

### 6. Analisis sentimen bertingkat untuk ulasan hotel Indonesia (2023)

- **Rujukan:** Retno Kusumaningrum, Iffa Zainan Nisa, Rahmat Jayanto, Rizka Putri Nawangsari, dan Adi Wibowo, “Deep learning-based application for multilevel sentiment analysis of Indonesian hotel reviews,” *Heliyon*, 9(6), e17147 (2023). [DOI](https://doi.org/10.1016/j.heliyon.2023.e17147) · [teks lengkap di PubMed Central](https://pmc.ncbi.nlm.nih.gov/articles/PMC10300332/).
- **Metode dan data:** aplikasi web menggunakan CNN untuk sentimen tingkat dokumen dan LSTM yang diperbaiki untuk level aspek; abstrak menyebut evaluasi pada tiga dataset dari tiga OTA.
- **Hasil:** F1 yang dilaporkan: 0,95 ± 0,03 untuk sentimen dokumen, 0,87 ± 0,02 untuk sentimen aspek, dan 0,92 ± 0,07 untuk deteksi polaritas aspek.
- **Keterbatasan / gap:** menggabungkan sentimen dokumen dan aspek; HOTELINS perlu menjaga keluaran per aspek dan tidak mengganti kelas aspek dengan sentimen keseluruhan. Nama OTA dan ukuran tiap dataset perlu dicatat setelah anggota memeriksa tabel full text.
- **Pemeriksaan:** metadata, abstrak, dan sumber full text diperiksa; verifikasi individual oleh anggota tetap diperlukan.

### 7. LSTM untuk ringkasan aspek ulasan hotel (2022)

- **Rujukan:** Rahmat Jayanto, Retno Kusumaningrum, dan Adi Wibowo, “Aspect-based sentiment analysis for hotel reviews using an improved model of long short-term memory,” *International Journal of Advances in Intelligent Informatics*, 8(3), 391–403 (2022). [DOI](https://doi.org/10.26555/ijain.v8i3.691) · [halaman penerbit](https://ijain.org/index.php/IJAIN/article/view/691).
- **Metode dan data:** LSTM dengan dua hidden layer dan pemilihan jumlah neuron otomatis. Hasil pencarian full-text penerbit menyebut 5.200 ulasan gabungan: 2.700 dikumpulkan dari sepuluh hotel Traveloka dan 2.500 dari studi sebelumnya; lima aspek dengan tiga polaritas.
- **Hasil:** micro-F1 model terbaik 0,7528, mengungguli baseline LSTM sebesar 0,1016.
- **Keterbatasan / gap:** penulis menyebut ukuran data latih yang terbatas dan ketidakseimbangan antar-aspek. Definisi polaritas/aspek dan protokol data perlu dibaca penuh sebelum hasil dijadikan pembanding.
- **Pemeriksaan:** metadata, abstrak, dan cuplikan full text penerbit diperiksa; anggota tetap perlu memeriksa bagian dataset dan hasil secara langsung.

### 8. LDA dan machine learning untuk ABSA ulasan hotel (2023)

- **Rujukan:** Nuraisa Novia Hidayati, “Improving Aspect-Based Sentiment Analysis for Hotel Reviews with Latent Dirichlet Allocation and Machine Learning Algorithms,” *Register: Jurnal Ilmiah Teknologi Sistem Informasi*, 9(2) (2023). [DOI yang benar](https://doi.org/10.26594/register.v9i2.3441) · [halaman penerbit](https://journal.unipdu.ac.id/index.php/register/article/view/3441).
- **Metode dan data:** LDA, LDA-filter, Word2Vec/Doc2Vec dan beberapa classifier untuk sepuluh aspek ulasan hotel Indonesia. Ringkasan CSV menyebut dataset `hoasa_absa-airy` dari IndoNLU dan 2.854 ulasan; angka dan rincian label perlu dikonfirmasi pada §2.1 full text.
- **Hasil:** abstrak menyatakan kombinasi LDA bigram + Word2Vec + LGBM menghasilkan rata-rata F1 86,6 pada sepuluh aspek.
- **Keterbatasan / gap:** ringkasan full text pada CSV menandai ambiguitas label “neutral” yang dapat berarti netral atau aspek tidak disebut, serta keterbatasan LDA pada ulasan sangat pendek. Ini relevan langsung dengan aturan HOTELINS bahwa `TIDAK_DISEBUT` bukan netral; anggota perlu memeriksa kutipan/halamannya.
- **Pemeriksaan:** halaman penerbit, DOI, dan abstrak diperiksa. **CSV mencantumkan DOI `v9n2`; publisher mencantumkan `v9i2` dan itulah yang dipakai di sini.** Full-text confirmation anggota masih diperlukan.

### 9. ABSA destinasi Bromo dari Google Maps (2023)

- **Rujukan:** Cynthia As Bahri dan Lya Hulliyyatus Suadaa, “Aspect-Based Sentiment Analysis in Bromo Tengger Semeru National Park Indonesia Based on Google Maps User Reviews,” *IJCCS*, 17(1), 79–90 (2023). [DOI](https://doi.org/10.22146/ijccs.77354) · [halaman penerbit](https://journal.ugm.ac.id/ijccs/article/view/77354).
- **Metode dan data:** ulasan Google Maps destinasi Bromo; abstrak menyebut aspek atraksi, fasilitas, akses, dan harga. Membandingkan SVM, Complement Naive Bayes, Logistic Regression, BERT, IndoBERT, dan mBERT. Jumlah 519 ulasan setelah praproses pada ringkasan CSV perlu diverifikasi di full text.
- **Hasil:** IndoBERT mencapai akurasi 91,48% dan F1 71,56%; SVM terbaik di kelompok machine learning dengan akurasi 89,16% dan F1 62,23%.
- **Keterbatasan / gap:** domain destinasi wisata dan empat aspek berbeda dari HOTELINS; abstrak tidak menyebut jenis averaging F1. Ringkasan CSV menyebut future work lintas destinasi, bukan keterbatasan eksplisit.
- **Pemeriksaan:** metadata dan abstrak penerbit diperiksa; ukuran dataset dan tabel evaluasi perlu dibaca anggota.

### 10. IndoBERT untuk ulasan objek wisata Baturraden (2024)

- **Rujukan:** Dany Candra Febrianto, Maulida Ayu Fitriani, Mahazam Afrad, dan Mutiara Auliya Khadija, “Aspect-Based Sentiment Analysis Using the IndoBERT Model on Visitor Reviews of Baturraden Tourist Attractions,” *Melek IT: Information Technology Journal*, 10(2), 157–166 (2024). [DOI](https://doi.org/10.30742/melekitjournal.v10i2.358) · [halaman penerbit](https://melekit-if.uwks.ac.id/melekit/article/view/358).
- **Metode dan data:** IndoBERT dan praproses teks pada ulasan pengunjung Baturraden; abstrak menyebut empat aspek pariwisata (attraction, accessibility, amenities, ancillary services).
- **Hasil:** abstrak melaporkan akurasi 94,61%, precision 83,22%, recall 96%, dan F1 88,11%; konvensi averaging tidak disebut pada abstrak.
- **Keterbatasan / gap:** abstrak menyebut variasi gaya bahasa/dialek dan ketidakseimbangan data. Domain objek wisata, bukan layanan hotel; ukuran dataset dan rincian dukungan kelas perlu diperiksa.
- **Pemeriksaan:** judul resmi, penulis, DOI, dan abstrak publisher diperiksa. **Judul CSV berbeda dari judul resmi publisher; matriks memakai judul publisher.**

## Sumber pelengkap dan hasil penyaringan

- **Azhar & Khodra (2020), konferensi ICAICTA:** “Fine-tuning Pretrained Multilingual BERT Model for Indonesian Aspect-based Sentiment Analysis,” [DOI publisher](https://doi.org/10.1109/ICAICTA49861.2020.9428882) · [IEEE Xplore](https://ieeexplore.ieee.org/document/9428882). Sumber langsung untuk ABSA ulasan Indonesia dan mBERT; abstrak menyatakan peningkatan F1 8% atas studi sebelumnya. Ini prosiding konferensi, bukan salah satu dari 10 kandidat jurnal di atas. Detail 9.448 instance, pembentukan sentence pairs, dan nilai tabel pada CSV harus dicek anggota pada full text.
- **Ganganwar & Rajalakshmi (2023), class imbalance:** “Employing synthetic data for addressing the class imbalance in aspect-based sentiment classification,” *Journal of Information and Telecommunication*. [DOI](https://doi.org/10.1080/24751839.2023.2270824) · [publisher PDF](https://www.tandfonline.com/doi/pdf/10.1080/24751839.2023.2270824?download=true). Menguji PEGASUS paraphrasing dan M2M100 back-translation pada SemEval restoran; back-translation melaporkan F1 76,09%, 71,97%, dan 74,69% pada SemEval 2014/2015/2016. Relevan sebagai metode imbalance, tetapi bukan domain hotel Indonesia.
- **Opitz (2024), evaluasi metrik:** “A Closer Look at Classification Evaluation Metrics and a Critical Reflection of Common Evaluation Practice,” *Transactions of the Association for Computational Linguistics*, 12, 820–836. [DOI publisher yang benar](https://doi.org/10.1162/tacl_a_00675) · [ACL Anthology](https://aclanthology.org/2024.tacl-1.46/). Rujukan metodologi untuk memilih/menjelaskan metrik. DOI arXiv pada CSV (`10.48550/arXiv.2404.16958`) adalah identitas preprint, bukan DOI penerbit TACL.
- **Dikeluarkan dari hitungan 10 inti:** Tangdilomban et al. (2026), “From Sparse Features to Transformers…” [DOI](https://doi.org/10.30871/jaic.v10i3.12610), membahas sentimen tingkat ulasan aplikasi perjalanan (positif/negatif), bukan ABSA; Singgalen (2025), “Performance Analysis of IndoBERT for Sentiment Classification in Indonesian Hotel Review Data,” [DOI](https://doi.org/10.47065/josh.v6i2.6505), adalah klasifikasi sentimen tingkat dokumen, bukan analisis per aspek. Keduanya masih dapat menjadi konteks, bukan bukti utama untuk ABSA.

## Sintesis awal dan pekerjaan yang tersisa

1. Sepuluh kandidat jurnal utama menyediakan DOI serta rekaman/abstrak penerbit yang dapat ditelusuri; ini adalah **kandidat**, belum keputusan akhir tentang kelayakan menurut rubrik dosen.
2. Dari ringkasan yang diperiksa, studi menggunakan jumlah aspek, domain, pembagian data, dan definisi kelas yang berbeda-beda. Angka akurasi/F1 tidak boleh diranking lintas-paper sebelum anggota membaca definisi label, split, averaging, dan support pada sumber aslinya.
3. Beberapa studi menyebut dua atau tiga polaritas; sumber Hidayati secara khusus menyoroti risiko menyamakan netral dengan aspek yang tidak disebut. HOTELINS harus tetap membedakan `TIDAK_DISEBUT` dari kelas netral sesuai kontrak proyek.
4. Belum ada klaim bahwa literatur global tidak mencakup tujuh aspek/empat kelas HOTELINS. Itu perlu dinilai setelah pembacaan full text, bukan disimpulkan dari 15 hasil pencarian ini.
5. **Belum terpenuhi:** setiap anggota membaca dan memverifikasi sedikitnya dua artikel; semua baris perlu konfirmasi full text dan halaman/tabel; izin penggunaan dataset perlu dicatat; reviewer A4 belum meninjau matriks.
