from django.conf import settings

from apps.analysis.models import ASPECT_CODES, AnalysisJob
from apps.reviews.models import Review
from ml.schema import Polarity, SCHEMA_VERSION


def current_analysis(review: Review) -> dict[str, object] | None:
    result = getattr(review, "analysis_result", None)
    if (
        result is None
        or result.review_version != review.version
        or result.model_version != settings.MODEL_VERSION
        or result.schema_version != SCHEMA_VERSION
    ):
        return None

    aspects = list(result.aspects.all())
    by_aspect = {aspect.aspect: aspect.polarity for aspect in aspects}
    if len(aspects) != len(ASPECT_CODES) or set(by_aspect) != set(ASPECT_CODES):
        return None

    return {
        "model_version": result.model_version,
        "aspects": [
            {"aspect": code, "polarity": by_aspect[code]} for code in ASPECT_CODES
        ],
        "complaint": any(
            polarity == Polarity.NEGATIF.name for polarity in by_aspect.values()
        ),
    }


def analysis_status(review: Review) -> str:
    if current_analysis(review) is not None:
        return AnalysisJob.Status.DONE
    job = getattr(review, "analysis_job", None)
    if (
        job is not None
        and job.target_review_version == review.version
        and job.target_model_version == settings.MODEL_VERSION
        and job.status
        in {
            AnalysisJob.Status.PENDING,
            AnalysisJob.Status.PROCESSING,
            AnalysisJob.Status.FAILED,
        }
    ):
        return job.status
    return "stale"


def public_review_data(review: Review) -> dict[str, object]:
    return {
        "id": str(review.pk),
        "guest_name": review.guest_name or "Tamu anonim",
        "rating": review.rating,
        "text": review.review_text,
        "reviewed_at": review.reviewed_at.isoformat() if review.reviewed_at else None,
        "created_at": review.created_at.isoformat(),
        "analysis": current_analysis(review),
    }


def admin_review_data(review: Review) -> dict[str, object]:
    data = public_review_data(review)
    job = getattr(review, "analysis_job", None)
    status = analysis_status(review)
    data.update(
        {
            "version": review.version,
            "source_type": review.source_type,
            "source_review_id": review.source_review_id,
            "import_batch_id": (
                str(review.import_batch_id) if review.import_batch_id else None
            ),
            "analysis_status": status,
            "analysis_error_code": (
                job.error_code
                if job is not None and status == AnalysisJob.Status.FAILED
                else None
            ),
        }
    )
    return data
