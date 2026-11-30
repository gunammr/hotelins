# Serah terima baseline-v1 untuk worker I1.3

Pemilik model A2 Agung; reviewer integrasi A5 Chokro. ZIP lokal `artifacts/models/baseline-v1.zip` berisi `baseline-v1/manifest.json` dan `baseline-v1/baseline.joblib`. Vectorizer dan tujuh classifier berasal dari run pertama M1.3 pada commit `ae55132`. Preprocessing `ml.preprocessing.ablation_text` menggunakan Sastrawi 1.0.1. Manifest mencatat urutan aspek, ID polaritas, versi paket, revisi preprocessing, dan checksum data serta model.

1. Ambil arsip tepercaya dari Agung melalui folder privat tim. Periksa hasil `Get-FileHash .\baseline-v1.zip -Algorithm SHA256` terhadap **f7e29cb0b5120cf01e3c98028abd096faa18adfe65222b6d6320427b7dd5c1bc** sebelum mengekstrak. Pertahankan versi lama saat memasang bundle baru.
2. Ekstrak ke direktori lokal baru. SHA-256 `baseline.joblib` adalah `2d1503105b348e4fa3f189f7a0f46955aeada81c319f1386e309a408fed40139`. Distribusikan ZIP hanya melalui kanal privat; joblib memuat kode dari artefak.
3. Pada Compose, isi `MODEL_HOST_DIR` dengan direktori akar bundle, misalnya `./artifacts/models`. Simpan `baseline-v1/manifest.json` dan `baseline-v1/baseline.joblib` di bawah direktori itu. Compose memilih subfolder `MODEL_VERSION=baseline-v1` dan me-mount-nya read-only sebagai `/models`. Buat ulang worker setelah perubahan mount/env.
4. Loader memerlukan dependency yang tercantum di manifest. Lock training Linux Python 3.12 mencakup semuanya. Untuk worker produksi, koordinasikan dengan A3/A5 agar Sastrawi 1.0.1 masuk ke dependency runtime terkunci lalu rebuild image. Smoke test model tidak memerlukan PyTorch. Pemeriksaan `check_worker` pada stack berjalan juga memerlukan koneksi database dan heartbeat.

Verifikasi pada Python 3.12 menggunakan ZIP yang diekstrak di direktori sementara dan entry point `apps.analysis.worker.load_worker_predictor`. Prediksi pada 100 record validation dibandingkan per aspek dengan `m13-run1/validation-target-predictions.npy`. Jalur ini menguji pemuatan dan prediksi sebelum integrasi antrean serta benchmark resource oleh A5.

### Mengulang perbandingan 700 label

Pada root repo di environment Python 3.12 dengan dependency training dan Django terpasang, ekstrak ZIP yang sudah diverifikasi sesuai langkah 1-3. Jalankan PowerShell berikut dengan artefak prediksi M1.3 pada folder run pertama.

~~~powershell
$env:DJANGO_SETTINGS_MODULE = "config.settings.dev"
$env:MODEL_DIR = "artifacts/models/baseline-v1"
@'
import sys
from pathlib import Path
import django
import numpy as np
django.setup()
from apps.analysis.worker import load_worker_predictor
from ml.evaluate import load_validation
from ml.schema import Polarity, validate_prediction

def offline(event, args):
    if event == "socket.connect":
        raise RuntimeError("Koneksi jaringan diblokir saat smoke test")
sys.addaudithook(offline)
rows = load_validation(Path("data/manifests/v1.json"), Path("data/processed/v1"))
outputs = load_worker_predictor().predict([r["text"] for r in rows])
for output in outputs:
    validate_prediction(output)
actual = [[Polarity[a["polarity"]].value for a in r["aspects"]] for r in outputs]
expected = np.load("artifacts/models/m13-run1/validation-target-predictions.npy")
assert expected.shape == (100, 7)
np.testing.assert_array_equal(actual, expected)
print("700/700 label validation cocok")
'@ | python -
~~~
