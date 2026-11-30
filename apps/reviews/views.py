from django.conf import settings
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import QueryDict
from django.shortcuts import get_object_or_404, render

from apps.analysis.models import ASPECT_CODES
from apps.analytics.services import get_analytics_data
from apps.analytics.views import _is_staff
from apps.hotels.models import Hotel
from apps.hotels.presentation import public_hotel_copy
from apps.reviews.filters import ReviewFilterError, filter_public_reviews
from apps.reviews.models import Review
from ml.schema import Aspect, Polarity, SCHEMA_VERSION


def _page_query(query_params: QueryDict, page: int) -> str:
    params = query_params.copy()
    params["page"] = str(page)
    return params.urlencode()


def _public_analysis(review: Review) -> dict | None:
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
            {
                "aspect": code,
                "aspect_label": Aspect[code].value,
                "polarity": by_aspect[code],
            }
            for code in ASPECT_CODES
        ],
        "complaint": any(
            polarity == Polarity.NEGATIF.name for polarity in by_aspect.values()
        ),
    }


def review_list(request):
    queryset = (
        Review.objects.select_related("hotel", "analysis_result")
        .prefetch_related("analysis_result__aspects")
        .order_by("-created_at", "id")
    )

    filter_errors: dict[str, list[str]] | None = None
    page = 1
    page_size = 20
    total = 0
    reviews: list[dict] = []
    summary = get_analytics_data(Review.objects.none())["summary"]

    try:
        queryset, page, page_size = filter_public_reviews(queryset, request.GET)
        total = queryset.count()
        summary = get_analytics_data(queryset)["summary"]
        offset = (page - 1) * page_size
        rows = list(queryset[offset : offset + page_size])
        reviews = [
            {
                "id": str(review.pk),
                "guest_name": review.guest_name or "Tamu anonim",
                "rating": review.rating,
                "text": review.review_text,
                "reviewed_at": review.reviewed_at,
                "created_at": review.created_at,
                "analysis": _public_analysis(review),
            }
            for review in rows
        ]
    except ReviewFilterError as exc:
        filter_errors = exc.fields

    total_pages = max(1, (total + page_size - 1) // page_size) if total else 1
    has_active_filters = any(
        request.GET.get(name)
        for name in (
            "q",
            "rating",
            "aspect",
            "polarity",
            "complaint",
            "date_from",
            "date_to",
        )
    )

    hotel = Hotel.objects.filter(singleton_key=1).first()
    return render(
        request,
        "public/review_list.html",
        {
            "reviews": reviews,
            "filter_errors": filter_errors,
            "filters": {
                "q": request.GET.get("q", ""),
                "rating": request.GET.get("rating", ""),
                "aspect": request.GET.get("aspect", ""),
                "polarity": request.GET.get("polarity", ""),
                "complaint": request.GET.get("complaint", ""),
                "date_from": request.GET.get("date_from", ""),
                "date_to": request.GET.get("date_to", ""),
            },
            "aspect_choices": [(code, Aspect[code].value) for code in ASPECT_CODES],
            "polarity_choices": [(p.name, p.name) for p in Polarity],
            "page": page,
            "page_size": page_size,
            "total": total,
            "summary": summary,
            "total_pages": total_pages,
            "has_prev": page > 1,
            "has_next": page < total_pages,
            "prev_query": _page_query(request.GET, page - 1) if page > 1 else "",
            "next_query": (
                _page_query(request.GET, page + 1) if page < total_pages else ""
            ),
            "has_active_filters": has_active_filters,
            "demo_banner": False,
            "page_title": "Ulasan",
            **public_hotel_copy(hotel),
        },
    )


def review_create(request):
    hotel = Hotel.objects.filter(singleton_key=1).first()
    return render(
        request,
        "public/review_form.html",
        {
            "hotel": hotel,
            "demo_banner": False,
            "page_title": "Berikan Ulasan",
            **public_hotel_copy(hotel),
        },
    )


@login_required(login_url="accounts:login")
@user_passes_test(_is_staff, login_url="accounts:login")
def admin_review_list(request):
    return render(request, "dashboard/reviews/list.html")


@login_required(login_url="accounts:login")
@user_passes_test(_is_staff, login_url="accounts:login")
def admin_review_detail(request, review_id):
    get_object_or_404(Review, pk=review_id)
    return render(
        request,
        "dashboard/reviews/detail.html",
        {"review_id": review_id},
    )


@login_required(login_url="accounts:login")
@user_passes_test(_is_staff, login_url="accounts:login")
def admin_imports(request):
    hotel = Hotel.objects.filter(singleton_key=1).first()
    return render(
        request,
        "dashboard/imports/index.html",
        {"hotel_id": str(hotel.pk) if hotel else ""},
    )
