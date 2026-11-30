import json
import uuid

from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views.csrf import csrf_failure as django_csrf_failure
from django.views.decorators.csrf import csrf_protect

from apps.analysis.models import ASPECT_CODES
from apps.hotels.models import Hotel
from apps.reviews.filters import ReviewFilterError, filter_public_reviews
from apps.reviews.models import Review
from apps.reviews.services import (
    IdempotencyConflict,
    create_review,
)
from apps.reviews.validation import ReviewValidationError
from ml.schema import Polarity, SCHEMA_VERSION


def _error(
    code: str,
    message: str,
    *,
    status: int,
    fields: dict[str, list[str]] | None = None,
) -> JsonResponse:
    error: dict[str, object] = {"code": code, "message": message}
    if fields is not None:
        error["fields"] = fields
    return JsonResponse({"error": error}, status=status)


def csrf_failure(request: HttpRequest, reason: str = "") -> HttpResponse:
    if request.path.startswith("/api/"):
        return _error(
            "csrf_failed",
            "Permintaan ditolak karena token CSRF tidak valid.",
            status=403,
        )
    return django_csrf_failure(request, reason=reason)


def _json_body(request: HttpRequest) -> object:
    if request.content_type != "application/json":
        raise ReviewValidationError(
            {"content_type": ["Kirim masukan dengan Content-Type application/json."]}
        )
    try:
        return json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ReviewValidationError(
            {"non_field_errors": ["Isi request bukan JSON UTF-8 yang valid."]}
        ) from None


def _public_review_data(review: Review) -> dict[str, object]:
    data: dict[str, object] = {
        "id": str(review.pk),
        "guest_name": review.guest_name or "Tamu anonim",
        "rating": review.rating,
        "text": review.review_text,
        "reviewed_at": review.reviewed_at.isoformat() if review.reviewed_at else None,
        "created_at": review.created_at.isoformat(),
        "analysis": None,
    }

    result = getattr(review, "analysis_result", None)
    if (
        result is None
        or result.review_version != review.version
        or result.model_version != settings.MODEL_VERSION
        or result.schema_version != SCHEMA_VERSION
    ):
        return data

    aspects = list(result.aspects.all())
    by_aspect = {aspect.aspect: aspect.polarity for aspect in aspects}
    if len(aspects) != len(ASPECT_CODES) or set(by_aspect) != set(ASPECT_CODES):
        return data

    data["analysis"] = {
        "model_version": result.model_version,
        "aspects": [
            {"aspect": code, "polarity": by_aspect[code]} for code in ASPECT_CODES
        ],
        "complaint": any(
            polarity == Polarity.NEGATIF.name for polarity in by_aspect.values()
        ),
    }
    return data


@csrf_protect
def review_collection(request: HttpRequest) -> JsonResponse:
    if request.method == "POST":
        return _create_public_review(request)
    if request.method == "GET":
        return _list_public_reviews(request)
    response = _error(
        "method_not_allowed",
        "Metode request tidak didukung.",
        status=405,
    )
    response["Allow"] = "GET, POST"
    return response


def _create_public_review(request: HttpRequest) -> JsonResponse:
    try:
        payload = _json_body(request)
        raw_key = request.headers.get("Idempotency-Key", "").strip()
        try:
            idempotency_key = uuid.UUID(raw_key)
        except (AttributeError, TypeError, ValueError):
            raise ReviewValidationError(
                {"idempotency_key": ["Idempotency-Key wajib berupa UUID."]}
            ) from None

        result = create_review(
            payload,
            idempotency_key=idempotency_key,
            source_type=Review.SourceType.WEB,
        )
    except ReviewValidationError as exc:
        return _error(
            "validation_error",
            "Masukan tidak valid.",
            status=400,
            fields=exc.fields,
        )
    except IdempotencyConflict:
        return _error(
            "idempotency_conflict",
            "Idempotency-Key sudah digunakan dengan payload berbeda.",
            status=409,
        )
    except Hotel.DoesNotExist:
        return _error(
            "hotel_unavailable",
            "Data hotel belum tersedia.",
            status=503,
        )

    review = result.review
    data = {
        "id": str(review.pk),
        "version": review.version,
        "analysis_status": review.analysis_job.status,
        "created_at": review.created_at.isoformat(),
    }
    return JsonResponse(
        {"data": data, "meta": {"schema_version": SCHEMA_VERSION}},
        status=200 if result.replayed else 201,
    )


def _list_public_reviews(request: HttpRequest) -> JsonResponse:
    queryset = (
        Review.objects.select_related("analysis_result")
        .prefetch_related("analysis_result__aspects")
        .order_by("-created_at", "id")
    )
    try:
        queryset, page, page_size = filter_public_reviews(queryset, request.GET)
    except ReviewFilterError as exc:
        return _error(
            "validation_error",
            "Filter tidak valid.",
            status=400,
            fields=exc.fields,
        )

    total = queryset.count()
    offset = (page - 1) * page_size
    reviews = queryset[offset : offset + page_size]
    return JsonResponse(
        {
            "data": [_public_review_data(review) for review in reviews],
            "meta": {
                "schema_version": SCHEMA_VERSION,
                "page": page,
                "page_size": page_size,
                "total": total,
            },
        }
    )
