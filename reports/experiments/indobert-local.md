# M2.3 — Training lokal Agung

Jalankan PowerShell dari root repo pada branch feature/M2.3-indobert-training. Untuk laptop Windows dengan NVIDIA gunakan Python 3.12 x64 dan environment terpisah. Bila perintah py -3.12 belum tersedia, pasang Python 3.12 x64 dengan Python Launcher dahulu. Lock requirements/train.txt proyek adalah wheel CPU Linux. Setup GPU Windows berikut memakai versi Torch dan Transformers eksperimen dengan wheel CUDA 12.6.

~~~powershell
py -3.12 -m venv .venv-m23
$p = ".\.venv-m23\Scripts\python.exe"
& $p -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cu126
& $p -m pip install transformers==4.52.4
& $p -c "import torch; assert torch.cuda.is_available(), 'CUDA belum aktif'; print(torch.__version__, torch.cuda.get_device_name(0))"
& $p -m ml.data --raw-dir Datasets --out-dir data/processed/v1 --manifest data/manifests/v1.json --verify-manifest
~~~

Lanjut setelah kedua pemeriksaan terakhir berhasil. Direktori checkpoint lokal bawaan adalah artifacts/models/upstream-indobert-c2cd0b5. Berkas sumber, revisi, dan prosedur jika perlu mengunduh ulang tercantum di indobert-smoke.md. Trainer memeriksa checksum sebelum memakai bobot. Manifest v1 yang sama sudah direview A2 dan terintegrasi pada G0. Nilai flag ekspor historis dipertahankan.

~~~powershell
& $p -m ml.indobert_grid --device cuda --microbatch 2 --output artifacts/models/m23-run1
~~~

Biarkan proses berjalan sampai exit 0 dan summary.json muncul. Setiap epoch selesai, terminal dan epochs.jsonl mencatat learning rate, loss dan mean macro-F1 validation. Dua kandidat memakai seed 42, LR 2e-5 dan 3e-5, maksimum lima epoch per kandidat, patience dua. Checkpoint terbaik menggunakan rata-rata macro-F1 tujuh aspek pada validation. Saat seri, kandidat terbaik terdahulu dipertahankan. Truncation untuk tokenizer, split, dan panjang 256 yang sama sudah tercatat di indobert-smoke.md. Trainer hanya membaca train dan validation.

Jika CUDA kehabisan memori, hentikan proses, jalankan ulang dengan --microbatch 1 --output artifacts/models/m23-run2. Effective batch tetap 16, kecuali batch terakhir. Setiap run membutuhkan folder output baru; run yang terputus harus dimulai ulang. Sediakan beberapa GB ruang kosong dan sambungkan daya selama training.

Output selected/ berisi encoder config, tokenizer, konfigurasi eksperimen dan bobot tujuh head bersama encoder. Trainer memuatnya kembali secara offline dan membandingkan metrik validation sebelum menulis summary.json. Untuk M3.3 serahkan summary.json dan epochs.jsonl kepada tim. Simpan selected/ lokal atau privat. Catat versi paket GPU dengan perintah berikut setelah run berhasil (sesuaikan nama folder).

~~~powershell
& $p -m pip freeze | Set-Content artifacts/models/m23-run1/environment.txt
~~~

Pemeriksaan pada main dbfea59 menemukan satu selisih metadata, rules_sha256, setelah RULES.md berubah. Ketiga ekspor identik byte per byte. Tunggu manifest dari A1 yang sudah diregenerasi dan direview untuk aturan terkini sebelum training. Jika manifest baru memakai path versi berbeda, berikan --manifest dan --data-dir yang sesuai.
