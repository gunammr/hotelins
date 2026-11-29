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
