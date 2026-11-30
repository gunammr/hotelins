"""PostgreSQL-backed analysis job lifecycle operations."""

import os
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import connection, transaction
from django.db.models import F, Q
from django.utils import timezone

from apps.analysis.models import AnalysisJob, AnalysisResult, AspectSentiment
from apps.reviews.models import Review
from ml.schema import (
    SCHEMA_VERSION,
    PredictionError,
    validate_prediction,
)

RETRY_DELAYS_SECONDS = (30, 60)
_ERROR_CODE_PATTERN = re.compile(r"^[a-z][a-z0-9_]{0,99}$")


@dataclass(frozen=True)
class JobClaim:
    job_id: uuid.UUID
    review_id: uuid.UUID
    review_text: str
    review_version: int
    model_version: str
    claim_token: uuid.UUID
    attempt: int


def worker_setting(name: str, default: int) -> int:
    raw_value = os.environ.get(name, str(default))
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ImproperlyConfigured(f"{name} must be a positive integer.") from exc
    if value < 1:
        raise ImproperlyConfigured(f"{name} must be a positive integer.")
    return value


def _active_model_version() -> str:
    value = settings.MODEL_VERSION
    if not isinstance(value, str) or not value.strip():
        raise ImproperlyConfigured("MODEL_VERSION must be configured.")
    return value.strip()


def _database_now() -> datetime:
    with connection.cursor() as cursor:
        cursor.execute("SELECT CURRENT_TIMESTAMP")
        value = cursor.fetchone()[0]
    if not timezone.is_aware(value):
        raise RuntimeError("Database clock must return a timezone-aware timestamp.")
    return value


def claim_next_job(
    *,
    lease_seconds: int | None = None,
    max_attempts: int | None = None,
) -> JobClaim | None:
    if lease_seconds is None:
        lease_seconds = worker_setting("ABSA_LEASE_SECONDS", 300)
    if max_attempts is None:
        max_attempts = worker_setting("ABSA_MAX_ATTEMPTS", 3)
    if lease_seconds < 1 or max_attempts < 1:
        raise ValueError("Lease duration and max attempts must be positive.")

    model_version = _active_model_version()
    with transaction.atomic():
        now = _database_now()
        lease_expires_at = now - timedelta(seconds=lease_seconds)

        AnalysisJob.objects.filter(
            status=AnalysisJob.Status.PROCESSING,
            locked_at__lte=lease_expires_at,
            attempts__gte=max_attempts,
        ).update(
            status=AnalysisJob.Status.FAILED,
            error_code="lease_expired",
            locked_at=None,
            claim_token=None,
            updated_at=now,
        )

        eligible = Q(
            status=AnalysisJob.Status.PENDING,
            available_at__lte=now,
            attempts__lt=max_attempts,
        ) | Q(
            status=AnalysisJob.Status.PROCESSING,
            locked_at__lte=lease_expires_at,
            attempts__lt=max_attempts,
        )
        job = (
            AnalysisJob.objects.filter(
                eligible,
                target_model_version=model_version,
                target_review_version=F("review__version"),
            )
            .order_by("available_at", "updated_at", "id")
            .select_for_update(skip_locked=True, of=("self",))
            .first()
        )
        if job is None:
            return None

        review = (
            Review.objects.select_for_update(skip_locked=True)
            .filter(pk=job.review_id)
            .first()
        )
        if review is None:
            return None

        is_due = (
            job.status == AnalysisJob.Status.PENDING and job.available_at <= now
        ) or (
            job.status == AnalysisJob.Status.PROCESSING
            and job.locked_at is not None
            and job.locked_at <= lease_expires_at
        )
        if (
            not is_due
            or job.attempts >= max_attempts
            or job.target_review_version != review.version
            or job.target_model_version != model_version
        ):
            return None

        job.status = AnalysisJob.Status.PROCESSING
        job.attempts += 1
        job.locked_at = now
        job.claim_token = uuid.uuid4()
        job.error_code = ""
        job.save(
            update_fields=(
                "status",
                "attempts",
                "locked_at",
                "claim_token",
                "error_code",
                "updated_at",
            )
        )
        return JobClaim(
            job_id=job.pk,
            review_id=review.pk,
            review_text=review.review_text,
            review_version=review.version,
            model_version=job.target_model_version,
            claim_token=job.claim_token,
            attempt=job.attempts,
        )


def _claim_is_current(job: AnalysisJob, review: Review, claim: JobClaim) -> bool:
    return (
        job.status == AnalysisJob.Status.PROCESSING
        and job.claim_token == claim.claim_token
        and job.attempts == claim.attempt
        and job.target_review_version == claim.review_version
        and job.target_model_version == claim.model_version
        and review.version == claim.review_version
        and _active_model_version() == claim.model_version
    )


def complete_job(claim: JobClaim, prediction: object) -> bool:
    validate_prediction(prediction)
    if prediction["model_version"] != claim.model_version:
        raise PredictionError("Prediction model_version does not match the job target.")

    with transaction.atomic():
        review = Review.objects.select_for_update().filter(pk=claim.review_id).first()
        if review is None:
            return False
        job = (
            AnalysisJob.objects.select_for_update()
            .filter(pk=claim.job_id, review_id=claim.review_id)
            .first()
        )
        if job is None or not _claim_is_current(job, review, claim):
            return False

        processed_at = _database_now()
        AnalysisResult.objects.filter(review_id=review.pk).delete()
        result = AnalysisResult.objects.create(
            review=review,
            review_version=claim.review_version,
            model_version=claim.model_version,
            schema_version=SCHEMA_VERSION,
            processed_at=processed_at,
        )
        AspectSentiment.objects.bulk_create(
            [
                AspectSentiment(
                    result=result,
                    aspect=item["aspect"],
                    polarity=item["polarity"],
                )
                for item in prediction["aspects"]
            ]
        )
        job.status = AnalysisJob.Status.DONE
        job.locked_at = None
        job.claim_token = None
        job.error_code = ""
        job.save(
            update_fields=(
                "status",
                "locked_at",
                "claim_token",
                "error_code",
                "updated_at",
            )
        )
        return True


def _safe_error_code(error_code: str) -> str:
    return error_code if _ERROR_CODE_PATTERN.fullmatch(error_code) else "worker_error"


def fail_job(
    claim: JobClaim,
    *,
    error_code: str,
    retryable: bool = True,
    max_attempts: int | None = None,
) -> bool:
    if max_attempts is None:
        max_attempts = worker_setting("ABSA_MAX_ATTEMPTS", 3)
    if max_attempts < 1:
        raise ValueError("Max attempts must be positive.")
    safe_error_code = _safe_error_code(error_code)

    with transaction.atomic():
        review = Review.objects.select_for_update().filter(pk=claim.review_id).first()
        if review is None:
            return False
        job = (
            AnalysisJob.objects.select_for_update()
            .filter(pk=claim.job_id, review_id=claim.review_id)
            .first()
        )
        if job is None or not _claim_is_current(job, review, claim):
            return False

        now = _database_now()
        should_retry = retryable and job.attempts < max_attempts
        job.status = (
            AnalysisJob.Status.PENDING if should_retry else AnalysisJob.Status.FAILED
        )
        job.available_at = (
            now + timedelta(seconds=RETRY_DELAYS_SECONDS[min(job.attempts - 1, 1)])
            if should_retry
            else job.available_at
        )
        job.locked_at = None
        job.claim_token = None
        job.error_code = safe_error_code
        job.save(
            update_fields=(
                "status",
                "available_at",
                "locked_at",
                "claim_token",
                "error_code",
                "updated_at",
            )
        )
        return True


def retry_failed_job(job_id: uuid.UUID) -> bool:
    """Requeue a failed job; the calling endpoint must enforce admin access."""
    model_version = _active_model_version()
    job_reference = AnalysisJob.objects.filter(pk=job_id).values("review_id").first()
    if job_reference is None:
        return False

    with transaction.atomic():
        review = (
            Review.objects.select_for_update()
            .filter(pk=job_reference["review_id"])
            .first()
        )
        if review is None:
            return False
        job = (
            AnalysisJob.objects.select_for_update()
            .filter(pk=job_id, review_id=review.pk)
            .first()
        )
        if job is None or job.status != AnalysisJob.Status.FAILED:
            return False

        job.status = AnalysisJob.Status.PENDING
        job.target_review_version = review.version
        job.target_model_version = model_version
        job.attempts = 0
        job.available_at = _database_now()
        job.locked_at = None
        job.claim_token = None
        job.error_code = ""
        job.save(
            update_fields=(
                "status",
                "target_review_version",
                "target_model_version",
                "attempts",
                "available_at",
                "locked_at",
                "claim_token",
                "error_code",
                "updated_at",
            )
        )
        return True
