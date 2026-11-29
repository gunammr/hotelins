from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import connection
from django.utils import timezone

from apps.analysis.models import AnalysisJob
from apps.reviews.models import Review


def enqueue_review(review: Review) -> AnalysisJob:
    if not connection.in_atomic_block:
        raise RuntimeError("enqueue_review must run inside transaction.atomic().")

    configured_version = settings.MODEL_VERSION
    if not isinstance(configured_version, str) or not configured_version.strip():
        raise ImproperlyConfigured("MODEL_VERSION must be configured.")
    model_version = configured_version.strip()

    job = AnalysisJob.objects.select_for_update().filter(review_id=review.pk).first()
    values = {
        "status": AnalysisJob.Status.PENDING,
        "target_review_version": review.version,
        "target_model_version": model_version,
        "attempts": 0,
        "available_at": timezone.now(),
        "locked_at": None,
        "claim_token": None,
        "error_code": "",
    }

    if job is None:
        return AnalysisJob.objects.create(review=review, **values)

    for field, value in values.items():
        setattr(job, field, value)
    job.save(update_fields=(*values.keys(), "updated_at"))
    return job
