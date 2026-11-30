"""Staff-only analytics API endpoints."""

from typing import Literal

from django.conf import settings
from django.http import HttpRequest, JsonResponse
from django.utils import timezone

from apps.analytics.services import get_analytics_data
from apps.reviews.filters import ReviewFilterError, filter_public_reviews
from apps.reviews.models import Review
from ml.schema import SCHEMA_VERSION


AnalyticsResource = Literal["summary", "aspects", "trends", "by_rating"]
_ANALYTICS_FILTERS = (
    "q",
    "rating",
    "aspect",
    "polarity",
    "complaint",
    "date_from",
    "date_to",
)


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


def analytics_resource(
    request: HttpRequest,
    resource: AnalyticsResource,
) -> JsonResponse:
    if not request.user.is_authenticated:
        return _error(
            "authentication_required",
            "Login diperlukan.",
            status=401,
        )
    if not request.user.is_staff:
        return _error(
            "permission_denied",
            "Akses hanya untuk staf.",
            status=403,
        )
    if request.method != "GET":
        response = _error(
            "method_not_allowed",
            "Metode request tidak didukung.",
            status=405,
        )
        response["Allow"] = "GET"
        return response

    try:
        queryset, _, _ = filter_public_reviews(Review.objects.all(), request.GET)
    except ReviewFilterError as exc:
        return _error(
            "validation_error",
            "Filter tidak valid.",
            status=400,
            fields=exc.fields,
        )

    selected_aspect = request.GET.get("aspect") or None
    analytics = get_analytics_data(
        queryset,
        selected_aspect=selected_aspect,
        filtered_trend_range=bool(
            request.GET.get("date_from") or request.GET.get("date_to")
        ),
    )
    effective_filters = {
        name: request.GET.get(name, "").strip()
        for name in _ANALYTICS_FILTERS
        if request.GET.get(name, "").strip()
    }
    return JsonResponse(
        {
            "data": analytics[resource],
            "meta": {
                "schema_version": SCHEMA_VERSION,
                "model_version": settings.MODEL_VERSION,
                "generated_at": timezone.now().isoformat(),
                "filters": effective_filters,
            },
        }
    )


def summary(request: HttpRequest) -> JsonResponse:
    return analytics_resource(request, "summary")


def aspects(request: HttpRequest) -> JsonResponse:
    return analytics_resource(request, "aspects")


def trends(request: HttpRequest) -> JsonResponse:
    return analytics_resource(request, "trends")


def by_rating(request: HttpRequest) -> JsonResponse:
    return analytics_resource(request, "by_rating")
