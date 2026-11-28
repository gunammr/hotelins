# M2.1 — Persiapan komputasi IndoBERT

Pemeriksaan Agung (A2), 28 November 2026, pada laptop Windows lokal. Reviewer A1.

| Pemeriksaan | Hasil |
|---|---|
| `nvidia-smi --query-gpu=name,memory.total --format=csv` | NVIDIA GeForce RTX 4060 Laptop GPU, 8188 MiB VRAM, exit 0 |
| `nvidia-smi` | Driver 592.82, dukungan CUDA driver 13.1, exit 0 |
| `python -VV` | Python 3.13.5, exit 0. Target proyek 3.12. |
| `python -c "import torch"` | PyTorch tidak terpasang di interpreter aktif. Probe CUDA melalui Torch berhenti saat import, exit 1. |
| Penyimpanan | Volume workspace menyediakan sekitar 321 GiB saat diperiksa. |
| Kuota | GPU fisik lokal tanpa kuota sesi cloud. Durasi ketersediaan laptop untuk run penuh belum dikonfirmasi. |

**Verifikasi GPU berhasil pada 28 November 2026.** Container sementara Linux dengan akses GPU menjalankan Python 3.12.16 dan PyTorch 2.7.1+cu126 (runtime CUDA 12.6). Operasi tensor pada RTX 4060 Laptop menghasilkan 1.0, exit 0. PyTorch mencatat NumPy belum terpasang di environment probe. Versi ini hanya digunakan untuk pemeriksaan akses komputasi. Durasi training, kebutuhan VRAM model dan lock eksperimen tetap dicatat saat M2.2.

Reproduksi dari PowerShell menggunakan Docker Desktop:

```powershell
@"
import subprocess
import sys
subprocess.run([sys.executable, "-m", "pip", "install", "--index-url", "https://download.pytorch.org/whl/cu126", "torch==2.7.1"], check=True)
import torch
print(sys.version, torch.__version__, torch.version.cuda, torch.cuda.get_device_name(0), torch.ones(1, device="cuda").item())
"@ | docker run --rm -i --gpus all python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 python -
```

Untuk M2.3, simpan checkpoint per konfigurasi dan seed pada folder lokal di luar Git. Catat epoch dan skor validation. Salin checkpoint terpilih, tokenizer, konfigurasi dan manifest ke bundle berversi di `artifacts/models/<version>/`. Simpan salinan privat beserta SHA-256 dan verifikasi checksum setelah penyalinan. Durasi run dan kebutuhan VRAM aktual diukur saat eksperimen.
