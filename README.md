# HOTELINS

HOTELINS adalah aplikasi web satu hotel untuk mengelola ulasan berbahasa Indonesia dan analisis sentimen berbasis tujuh aspek. Aplikasi menggunakan Django, PostgreSQL, template server-side, dan worker terpisah untuk prediksi. Lihat `PLANNING.md` untuk status task/gate dan `RULES.md` untuk kontrak data, kerja model, serta standar proyek.

Panduan ini memakai **Docker Compose di Windows PowerShell** sebagai jalur utama. Compose development menjalankan PostgreSQL, web, inisialisasi database satu kali, dan worker. Bundle model tidak disimpan di Git, tidak diunduh, dan tidak dilatih otomatis saat aplikasi dimulai.

## Persyaratan

- Docker Desktop dengan Linux containers dan Docker Compose v2.
- Git dan checkout repository ini.
- Bundle model tepercaya dari tim hanya jika ingin mencoba prediksi nyata; aplikasi web dapat dibuka tanpa bundle.

Pastikan PowerShell berada di folder utama repository sebelum menjalankan perintah di bawah.

## Jalankan aplikasi dengan Docker

### 1. Siapkan konfigurasi lokal

Salin contoh konfigurasi jika `.env` belum ada:

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Buka `.env` di editor dan ganti `DJANGO_SECRET_KEY` serta `POSTGRES_PASSWORD` dengan nilai lokal yang tidak dipakai di tempat lain. Jangan commit atau mengirim `.env`. Untuk menjalankan stack development, `DJANGO_SETTINGS_MODULE=config.settings.dev`, `DB_HOST=db`, dan port host `8000` harus sesuai konfigurasi contoh. `MODEL_VERSION=baseline-v1` adalah nama versi default, **bukan bukti bahwa bundle tersebut tersedia**.

### 2. Build dan mulai layanan

```powershell
docker compose -f compose.yaml -f compose.dev.yaml config --quiet
docker compose -f compose.yaml -f compose.dev.yaml up --build -d
docker compose -f compose.yaml -f compose.dev.yaml ps
docker compose -f compose.yaml -f compose.dev.yaml logs --tail=100 init web worker
```

Layanan `init` menerapkan migration dan menjalankan `seed_hotel` secara idempoten. Seed membuat satu hotel demo, bukan data hotel terverifikasi. Jika startup gagal, baca log `db`, `init`, `web`, dan `worker` sebelum mengulang perintah.

### 3. Periksa web dan buka halaman

```powershell
docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py check
Invoke-WebRequest -Uri http://127.0.0.1:8000/health/live/ -UseBasicParsing
Invoke-WebRequest -Uri http://127.0.0.1:8000/health/ready/ -UseBasicParsing
```

Kedua endpoint health mengembalikan HTTP 200 bila web hidup dan database/schema siap. Readiness web tidak membuktikan worker/model siap.

| Halaman | URL |
|---|---|
| Beranda | `http://127.0.0.1:8000/` |
| Tentang/profil hotel | `http://127.0.0.1:8000/hotel/` |
| Jenis kamar | `http://127.0.0.1:8000/rooms/` |
| Ulasan publik | `http://127.0.0.1:8000/reviews/` |
| Form ulasan | `http://127.0.0.1:8000/reviews/new/` |
| Login staf | `http://127.0.0.1:8000/accounts/login/` |
| Dashboard admin | `http://127.0.0.1:8000/dashboard/` |
| Manajemen ulasan | `http://127.0.0.1:8000/dashboard/reviews/` |
| Impor ulasan | `http://127.0.0.1:8000/dashboard/imports/` |
| Analisis sentimen/aspek/keluhan | `http://127.0.0.1:8000/dashboard/sentiment/`, `/dashboard/aspects/`, `/dashboard/complaints/` |

### 4. Buat akun login staf

Tidak ada akun admin atau password demo bawaan. Buat akun staf/superuser sendiri:

```powershell
docker compose -f compose.yaml -f compose.dev.yaml exec web python manage.py createsuperuser
```

Ikuti prompt username, email (opsional), dan password, lalu login di `/accounts/login/`. Hanya akun staf aktif yang dapat mengakses dashboard admin. Jangan menaruh password pada command, README, atau Git.

### 5. Isi data demo untuk tampilan (opsional)

Jika database masih kosong atau hanya berisi placeholder awal dan kelompok ingin melihat tampilan publik serta dashboard terisi penuh (profil hotel, 6 fasilitas, 3 tipe kamar dengan foto, galeri, dan 55 ulasan fiksi bahasa Indonesia beserta hasil analisisnya):

```powershell
docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py seed_demo
```

Perintah ini idempoten (aman dijalankan ulang). Untuk mengganti ulang ulasan demo hasil seed sebelumnya tanpa menghapus ulasan lain, tambahkan `--force`.

## Pasang dan gunakan bundle model

1. Minta bundle melalui kanal artefak tim yang disetujui. Pastikan sumber bundle tepercaya dan cocok dengan versi dependency aplikasi; file joblib/pickle tidak aman bila berasal dari sumber tidak tepercaya.
2. Verifikasi checksum/manifest yang diberikan, lalu ekstrak **isi** bundle ke folder versi, misalnya `artifacts/models/baseline-v1/`. File utama harus berada langsung di folder versi, bukan satu tingkat subfolder tambahan (`manifest.json` untuk baseline atau `experiment.json` untuk IndoBERT). Jangan memasukkan bundle ke Git.
3. Pastikan `.env` menunjuk ke folder dan versi yang benar. Untuk baseline default:

   ```text
   MODEL_HOST_DIR=./artifacts/models
   MODEL_VERSION=baseline-v1
   ```

   `MODEL_VERSION` harus cocok dengan identitas bundle. Jika memakai versi lain, ubah nilainya sebelum menjalankan ulang worker.
4. Recreate worker agar konfigurasi dan bind mount model terbaca, lalu cek loader:

   ```powershell
   docker compose -f compose.yaml -f compose.dev.yaml up -d --force-recreate worker
   docker compose -f compose.yaml -f compose.dev.yaml exec -T worker python manage.py check_worker
   ```

   Hasil yang diharapkan dengan bundle valid adalah `Worker ready` dan exit code 0. Mount model bersifat read-only. Untuk alur satu ulasan dengan model nyata, ada test opt-in di bawah.

### Jika bundle belum tersedia

Web tetap dapat digunakan untuk halaman dan pengembangan UI, tetapi worker tidak dapat membuat prediksi. Ulasan baru akan menunggu analisis; `check_worker` melaporkan `model_missing` dan exit code nonzero. Ini bukan bukti bahwa model lulus atau bahwa alur prediksi selesai. Jangan mengganti error dengan predictor palsu, mengubah `MODEL_VERSION` agar cocok dengan folder kosong, atau mengklaim hasil model. Training/evaluasi adalah proses terpisah yang dimiliki A2; ikuti protokol pada `RULES.md` dan jangan menjalankan training besar sebagai bagian startup aplikasi.

## Test dan pemeriksaan kualitas

Jalankan command berikut pada stack development. Django membuat database uji terpisah untuk tes; database aplikasi lokal tidak di-flush.

### Stack Docker disposable terisolasi (M4.1 / D2.3)

`compose.test.yaml` adalah stack mandiri; jangan gabungkan dengan `compose.yaml` atau `compose.dev.yaml`. Database hanya dapat diakses melalui jaringan internal project test dan memakai volume project-scoped `test_postgres_data`. Jangan gunakan project name `hotelins` atau project yang sama untuk workload berbeda.

Buat project dan file environment sementara dari root repository. Password PostgreSQL dan secret Django dibuat acak, hanya untuk test, dan tidak ditampilkan. Jangan salin nilai dari `.env` development:

```powershell
$runId = (Get-Date -Format 'yyyyMMddHHmmss') + '-' + [guid]::NewGuid().ToString('N').Substring(0, 8)
$project = "hotelins-m4-baseline-$runId"
$envFile = Join-Path $env:TEMP "$project.env"
if (Test-Path -LiteralPath $envFile) { throw "File test env sudah ada: $envFile" }

function New-TestSecret {
    param([int]$byteCount)
    $bytes = New-Object byte[] $byteCount
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    return [Convert]::ToBase64String($bytes)
}

$dbPassword = New-TestSecret 32
$djangoSecret = New-TestSecret 48
@"
TEST_COMPOSE_PROJECT=$project
TEST_POSTGRES_DB=hotelins_test
TEST_POSTGRES_USER=hotelins_test
TEST_POSTGRES_PASSWORD=$dbPassword
TEST_DJANGO_SECRET_KEY=$djangoSecret
TEST_WEB_PORT=18080
"@ | Set-Content -LiteralPath $envFile -Encoding ascii
Remove-Variable dbPassword, djangoSecret
$account = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
& icacls.exe $envFile /inheritance:r /grant:r "$($account):(M)" | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Gagal membatasi akses file test env.' }

$composeArgs = @('-p', $project, '--env-file', $envFile, '-f', 'compose.test.yaml')
```

Simpan file env tersebut di `%TEMP%` dengan ACL hanya untuk akun Windows saat ini. Pilih port web test yang sedang bebas jika `18080` telah digunakan. Semua perintah Compose berikut harus memakai `$composeArgs`; file env ini memuat nilai test, bukan `.env` development.

Validasi konfigurasi tanpa memulai container. Jangan menampilkan output lengkap `config`, karena environment efektif berisi secret. Pemeriksaan berikut hanya mencetak properti non-secret:

```powershell
docker compose @composeArgs config --quiet
if ($LASTEXITCODE -ne 0) { throw 'Konfigurasi Compose test tidak valid.' }
$config = (docker compose @composeArgs config --format json | ConvertFrom-Json)
if ($LASTEXITCODE -ne 0) { throw 'Gagal membaca konfigurasi Compose test.' }

$dbMount = @($config.services.db.volumes | Where-Object { $_.target -eq '/var/lib/postgresql/data' })[0]
$testVolume = $config.volumes.test_postgres_data
$workerMount = $config.services.worker.volumes[0]
$externalNetworks = @($config.networks.PSObject.Properties | Where-Object { $_.Value.external -eq $true })
if ($config.name -ne $project -or $dbMount.source -ne 'test_postgres_data' -or
    $testVolume.name -ne "${project}_test_postgres_data" -or
    $testVolume.name -eq 'hotelins_postgres_data' -or
    $config.services.db.ports -or $externalNetworks.Count -gt 0) {
    throw 'Isolasi project, volume, port, atau network test tidak sesuai.'
}
if ($config.services.web.environment.MODEL_VERSION -ne 'baseline-v1' -or
    $config.services.worker.environment.MODEL_VERSION -ne 'baseline-v1' -or
    $config.services.worker.environment.MODEL_DIR -ne '/models') {
    throw 'Konfigurasi model web/worker tidak sesuai.'
}
$expectedBundle = (Resolve-Path '.\artifacts\models\baseline-v1').Path
if ($workerMount.source -ne $expectedBundle -or $workerMount.target -ne '/models' -or
    -not $workerMount.read_only) {
    throw 'Mount bundle baseline worker tidak sesuai.'
}

[pscustomobject]@{
    Project = $config.name
    Database = $config.services.db.environment.POSTGRES_DB
    DbHost = $config.services.worker.environment.DB_HOST
    DbVolume = $testVolume.name
    DbPortsPublished = [bool]$config.services.db.ports
    ExternalNetworks = $externalNetworks.Count
    WebPort = $config.services.web.ports[0].published
    WebModel = $config.services.web.environment.MODEL_VERSION
    WorkerModel = $config.services.worker.environment.MODEL_VERSION
    WorkerModelDir = $config.services.worker.environment.MODEL_DIR
    WorkerModelMount = "$($workerMount.source) -> $($workerMount.target)"
    WorkerModelMountReadOnly = $workerMount.read_only
}
```

Pastikan pula file ini tidak memuat `env_file`, referensi `hotelins_postgres_data`, atau deklarasi network external sebelum menjalankannya. Kemudian mulai **stack test saja**. `init` menjalankan migrasi dan `seed_hotel` hanya terhadap database `hotelins_test`:

```powershell
docker compose @composeArgs up --build -d
docker compose @composeArgs ps -a
docker compose @composeArgs exec -T worker python manage.py check_worker
Invoke-WebRequest -Uri 'http://127.0.0.1:18080/health/ready/' -UseBasicParsing
```

Untuk smoke satu review sintetis melalui aplikasi, gunakan sesi dan CSRF, lalu pastikan job selesai dengan versi model dan tujuh aspek yang benar:

```powershell
$baseUrl = 'http://127.0.0.1:18080'
$session = New-Object Microsoft.PowerShell.Commands.WebRequestSession
Invoke-WebRequest -Uri "$baseUrl/reviews/new/" -WebSession $session -UseBasicParsing | Out-Null
$csrf = $session.Cookies.GetCookies([uri]$baseUrl) |
    Where-Object { $_.Name -eq 'csrftoken' } | Select-Object -First 1
if (-not $csrf) { throw 'Cookie CSRF tidak ditemukan.' }

$marker = 'SMOKE-BASELINE-' + [guid]::NewGuid().ToString('N')
$headers = @{
    'X-CSRFToken' = $csrf.Value
    'Idempotency-Key' = [guid]::NewGuid().ToString()
}
$body = @{
    rating = 4
    text = 'Uji sintetis: kamar bersih dan pelayanan ramah.'
    guest_name = $marker
} | ConvertTo-Json -Compress
$submitted = Invoke-RestMethod -Uri "$baseUrl/api/v1/reviews/" -Method Post `
    -ContentType 'application/json' -WebSession $session -Headers $headers -Body $body
$reviewId = $submitted.data.id

$deadline = (Get-Date).AddMinutes(5)
$publicReview = $null
do {
    $page = Invoke-RestMethod -Uri "$baseUrl/api/v1/reviews/" -WebSession $session
    $publicReview = $page.data | Where-Object { $_.id -eq $reviewId } | Select-Object -First 1
    if ($publicReview -and $publicReview.analysis) { break }
    Start-Sleep -Seconds 2
} while ((Get-Date) -lt $deadline)
if (-not $publicReview -or -not $publicReview.analysis) { throw 'Hasil analisis belum tersedia.' }
if ($publicReview.analysis.model_version -ne 'baseline-v1' -or
    $publicReview.analysis.aspects.Count -ne 7) {
    throw 'Hasil smoke tidak memenuhi kontrak model/aspek.'
}

$verify = "from apps.reviews.models import Review; from apps.analysis.models import AnalysisJob, AnalysisResult, AspectSentiment; review=Review.objects.get(pk='$reviewId'); job=AnalysisJob.objects.get(review=review); result=AnalysisResult.objects.get(review=review); count=AspectSentiment.objects.filter(result=result).count(); print('status=%s model_version=%s aspects=%d' % (job.status, result.model_version, count)); assert job.status == 'done' and result.model_version == 'baseline-v1' and count == 7"
docker compose @composeArgs exec -T web python manage.py shell --no-startup -c $verify
if ($LASTEXITCODE -ne 0) { throw 'Verifikasi hasil smoke gagal.' }
```

Untuk workload D2.3, ulangi pembuatan env dengan prefix project `hotelins-d23-1000` (bukan `hotelins-m4-baseline`) dan file env baru. Dengan demikian Compose membuat volume test baru dan data 1.000 ulasan tidak bercampur dengan M4.1. Jangan mengganti project name untuk melanjutkan workload yang masih berjalan.

Setelah bukti pengujian disimpan, cleanup hanya volume test yang labelnya cocok. Tangkap dan validasi nama volume ketika container DB masih ada; jangan memakai `down -v`:

```powershell
$dbContainer = docker compose @composeArgs ps -q db
if (-not $dbContainer) { throw 'Container DB test tidak ditemukan; volume tidak dihapus.' }
$containerInfo = (docker inspect $dbContainer | ConvertFrom-Json)[0]
$mount = $containerInfo.Mounts | Where-Object { $_.Destination -eq '/var/lib/postgresql/data' }
if ($mount.Type -ne 'volume') { throw 'Mount DB test bukan named volume.' }
$volumeName = $mount.Name
$volumeInfo = (docker volume inspect $volumeName | ConvertFrom-Json)[0]
if ($volumeName -eq 'hotelins_postgres_data' -or
    $volumeInfo.Labels.'com.docker.compose.project' -ne $project -or
    $volumeInfo.Labels.'com.docker.compose.volume' -ne 'test_postgres_data' -or
    $volumeInfo.Labels.'com.hotelins.purpose' -ne 'disposable-test') {
    throw 'Label volume tidak cocok; batalkan cleanup.'
}

docker compose @composeArgs down
if ($LASTEXITCODE -ne 0) { throw 'Gagal menghentikan project test.' }
docker volume rm $volumeName
if ($LASTEXITCODE -ne 0) { throw 'Gagal menghapus volume test yang telah diverifikasi.' }
Remove-Item -LiteralPath $envFile
```

Jangan hapus volume development. File env test hanya dihapus setelah stack test berhenti dan volume test yang tepat sudah dibersihkan.

```powershell
# Pemeriksaan konfigurasi Django dan migration
docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py check
docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py makemigrations --check --dry-run

# Suite aplikasi pada PostgreSQL
docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py test apps tests

# Suite unit ML
docker compose -f compose.yaml -f compose.dev.yaml exec -T web python -m unittest discover -s ml/tests -p "test_*.py"

# Regression test tertentu, bila diperlukan
docker compose -f compose.yaml -f compose.dev.yaml exec -T web python manage.py test tests.integration.test_review_flow

# Lint dan format
docker compose -f compose.yaml -f compose.dev.yaml exec -T web python -m ruff check .
docker compose -f compose.yaml -f compose.dev.yaml exec -T web python -m ruff format --check .
```

CI menjalankan pemeriksaan Django, migration, suite aplikasi, suite ML, Ruff lint, dan format. Untuk smoke integrasi dengan model nyata, pasang bundle tepercaya terlebih dahulu; test berikut berjalan opt-in dan menggunakan database uji:

```powershell
docker compose -f compose.yaml -f compose.dev.yaml run --rm --no-deps -e HOTELINS_REAL_MODEL_SMOKE=1 -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 worker python manage.py test tests.integration.test_real_model_flow
```

Test ini hanya membuktikan integrasi model pada skenario yang dicakup, bukan kualitas model, UAT, benchmark 1.000 ulasan, atau pemenuhan NFR. Catat command dan hasil aktual pada dokumen testing; jangan menyalin hasil historis sebagai hasil run baru.

## Mode lokal tanpa Docker (opsional)

Mode ini memerlukan Python 3.12, PostgreSQL 17 yang sudah berjalan, serta database dan role lokal yang dibuat sebelumnya. Docker Compose lebih direkomendasikan karena menyiapkan layanan database dan worker.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --require-hashes -r requirements\base.txt -r requirements\dev.txt

$env:DJANGO_SETTINGS_MODULE = "config.settings.dev"
$env:DJANGO_SECRET_KEY = "local-only-change-this-value"
$env:DJANGO_DEBUG = "1"
$env:POSTGRES_DB = "hotelins"
$env:POSTGRES_USER = "hotelins"
$env:POSTGRES_PASSWORD = "<password-database-lokal>"
$env:DB_HOST = "127.0.0.1"
$env:DB_PORT = "5432"

python manage.py migrate
python manage.py seed_hotel
python manage.py createsuperuser
python manage.py runserver
```

Perintah di atas menjalankan web saja. Untuk memproses job analisis, jalankan `python manage.py run_absa_worker` di terminal kedua dengan variabel database yang sama dan `MODEL_DIR` menunjuk ke bundle yang valid. IndoBERT memerlukan dependency inference yang cocok; gunakan image worker Docker yang terkunci agar versi library tidak berbeda.

Di terminal kedua, aktifkan virtual environment yang sama, ulangi assignment variabel database dari blok di atas, lalu jalankan worker dengan bundle baseline lokal:

```powershell
$env:MODEL_DIR = (Resolve-Path .\artifacts\models\baseline-v1).Path
$env:MODEL_VERSION = "baseline-v1"
python manage.py run_absa_worker
```

Worker berjalan terus di terminal tersebut. Jalankan `python manage.py check_worker` dari terminal ketiga dengan variabel database yang sama untuk memeriksa heartbeat/model.

## Berhenti dan data lokal

```powershell
docker compose -f compose.yaml -f compose.dev.yaml down
```

Perintah ini menghentikan container tetapi mempertahankan volume PostgreSQL. Jangan memakai `docker compose down -v` kecuali memang berniat menghapus seluruh data database lokal. Secret, database lokal, bundle model, dataset, dan ulasan operasional tidak boleh masuk Git.

## Dependency dan lockfile

Dependency langsung dideklarasikan di `requirements/base.in` dan `requirements/dev.in`; lock `.txt` dihasilkan dengan pip-tools dan dipasang dengan hash. Perubahan dependency dilakukan dengan Python 3.12 dan lock diperbarui bersama:

```powershell
python -m pip install --require-hashes -r requirements/dev.txt
python -m piptools compile --generate-hashes --allow-unsafe --strip-extras --output-file requirements/base.txt requirements/base.in
python -m piptools compile --generate-hashes --allow-unsafe --strip-extras --output-file requirements/dev.txt requirements/dev.in
```

Jalankan pemeriksaan CI yang relevan sebelum mengirim perubahan lockfile. Jangan memasukkan dependency training ke image web tanpa kebutuhan yang disetujui.
