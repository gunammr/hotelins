# HOTELINS

HOTELINS is a single-hotel web application for managing Indonesian-language
reviews and aspect-based sentiment analysis. This repository is being built
incrementally; only features documented as implemented should be considered
available.

## Development requirements

- Python 3.12
- PostgreSQL 17
- pip

## Local setup

Create and activate a virtual environment, then install the committed lockfiles:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --require-hashes -r requirements\base.txt -r requirements\dev.txt
```

Provide a local PostgreSQL database and set its connection variables in the
current PowerShell session. Do not commit credentials:

```powershell
$env:POSTGRES_DB = "hotelins"
$env:POSTGRES_USER = "hotelins"
$env:POSTGRES_PASSWORD = "<local-password>"
$env:DB_HOST = "127.0.0.1"
$env:DB_PORT = "5432"
```

Apply migrations, run checks and tests, then start the development server:

```powershell
python manage.py migrate
python manage.py check
python manage.py test apps tests
python -m unittest discover -s ml/tests -p "test_*.py"
python -m ruff check .
python -m ruff format --check .
python manage.py runserver
```

The web health endpoints are `/health/live/` and `/health/ready/`. Readiness
requires a reachable PostgreSQL database with all migrations applied.

## Docker development quickstart

If `.env` does not exist, copy `.env.example` to `.env` and set local secrets.
Keep `.env` out of Git. Obtain a trusted model bundle from the team and place
its files under `artifacts/models/<MODEL_VERSION>/`; the default is
`artifacts/models/baseline-v1/`. Set `MODEL_VERSION` in `.env` to the bundle's
version. The worker mounts that directory read-only at `/models`. The model
bundle is not downloaded or trained at startup.

```powershell
docker compose -f compose.yaml -f compose.dev.yaml up --build -d
docker compose -f compose.yaml -f compose.dev.yaml ps
docker compose -f compose.yaml -f compose.dev.yaml exec worker python manage.py check_worker
```

Open `http://127.0.0.1:8000/`. The one-time `init` service applies migrations
and creates an idempotent demo hotel. Replace its demo details with verified
hotel information before operational use. If the bundle is absent or invalid,
`check_worker` exits nonzero and reports the loader error code.

With a trusted `indobert-m23` bundle installed and that version selected in
`.env`, run the optional real-model integration smoke against a temporary Django
test database. The normal test suite skips this test when the flag is absent.

```powershell
docker compose -f compose.yaml -f compose.dev.yaml run --rm --no-deps -e HOTELINS_REAL_MODEL_SMOKE=1 -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 worker python manage.py test tests.integration.test_real_model_flow
```

## Dependency locks

Direct dependencies are declared in `requirements/base.in` and
`requirements/dev.in`; the corresponding `.txt` files are generated with
pip-tools and must be installed with hash checking. Regenerate the locks using
Python 3.12:

```powershell
python -m pip install --require-hashes -r requirements/dev.txt
python -m piptools compile --generate-hashes --allow-unsafe --strip-extras --output-file requirements/base.txt requirements/base.in
python -m piptools compile --generate-hashes --allow-unsafe --strip-extras --output-file requirements/dev.txt requirements/dev.in
```

Run the CI checks before committing updated locks.
