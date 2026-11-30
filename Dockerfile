
# syntax=docker/dockerfile:1

# Common base
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Runtime dependencies
FROM base AS runtime-deps

RUN python -m venv /opt/venv

COPY requirements/base.txt /tmp/requirements/base.txt

RUN pip install --no-cache-dir \
    --require-hashes \
    -r /tmp/requirements/base.txt

# Development dependencies
FROM runtime-deps AS development

COPY requirements/dev.txt /tmp/requirements/dev.txt

RUN pip install --no-cache-dir \
    --require-hashes \
    -r /tmp/requirements/dev.txt

COPY . .

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# CPU inference dependencies; kept out of web/runtime images.
FROM runtime-deps AS inference

COPY requirements/train.txt /tmp/requirements/train.txt

RUN pip install --no-cache-dir \
    --require-hashes \
    -r /tmp/requirements/train.txt \
    && python -c "import torch; assert torch.version.cuda is None, torch.version.cuda"

RUN addgroup --system app \
    && adduser --system --ingroup app app

COPY --chown=app:app . .

USER app

CMD ["python", "manage.py", "run_absa_worker"]

# Production/runtime image

FROM runtime-deps AS runtime

RUN addgroup --system app \
    && adduser --system --ingroup app app

COPY --chown=app:app . .

# Pastikan user app dapat menulis staticfiles
RUN mkdir -p /app/staticfiles \
    && chown app:app /app \
    && chown app:app /app/staticfiles

USER app

RUN DJANGO_SETTINGS_MODULE=config.settings.build \
    python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-", "--error-logfile", "-"]
