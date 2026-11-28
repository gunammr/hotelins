# Asal dan batas penggunaan dataset

Dicatat A1 pada 28 November 2026; reviewer A2 belum menyetujui manifest.

- Sumber proyek: [IndoHotelABSA, Mendeley versi 1](https://data.mendeley.com/datasets/9vhzg5wkf9/1), DOI `10.17632/9vhzg5wkf9.1`.
- Penulis: Xaverius Sika, Eko Sediyono, Irwan Sembiring, Teguh Wahyono, Ekoarip Winanto.
- Metadata Mendeley menampilkan CC BY 4.0. [Datasheet repository](https://github.com/robotumbel/IndoHotelABSA/blob/main/docs/datasheet.md), bagian Distribution, membedakan kontribusi penulis dengan teks ulasan/nama hotel pihak ketiga; teks disebut untuk riset akademik nonkomersial dengan atribusi sumber. Jangan menganggap CC BY mencakup seluruh teks pihak ketiga.
- Kebijakan tim: raw/processed tidak di Git. Gunakan lokal untuk riset HOTELINS dengan atribusi dataset dan Google Maps. Izin redistribusi tambahan tidak diklaim sudah diperoleh.
- Raw sudah ada di laptop sebelum pekerjaan ini. Hash lokal `v1.json` cocok dengan draft 26–27 November. Riwayat unduh dan kecocokan byte dengan deposit daring belum dibuktikan; jangan mengklaim verifikasi download.
- `dataset_merged` tidak dibaca pipeline QA/ekspor dan tidak boleh dipakai fit/tuning.

Turunan: train membuang ID 1327 (duplikat 1265) dan 2039 (overlap test 1047), lalu memperluas label melalui enum F2. Gold tidak dibuang. Teks output tetap sama dengan sumber; normalisasi hanya kunci leakage. Near-duplicate semantik belum diperiksa.
