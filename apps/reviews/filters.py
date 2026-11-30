import re
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db.models import Count, Exists, OuterRef, Q, QuerySet
from django.http import QueryDict

from apps.analysis.models import AnalysisResult, AspectSentiment
from apps.reviews.models import Review
from ml.schema import Aspect, Polarity, SCHEMA_VERSION


_FILTER_PARAMETERS = {
    "q",
    "rating",
    "aspect",
    "polarity",
    "complaint",
    "date_from",
    "date_to",
    "page",
    "page_size",
}


class ReviewFilterError(ValueError):
    def __init__(self, fields: dict[str, list[str]]) -> None:
        super().__init__("Filter ulasan tidak valid.")
        self.fields = fields


def _single_parameter(
    query_params: QueryDict,
    name: str,
    errors: dict[str, list[str]],
) -> str:
    values = query_params.getlist(name)
    if len(values) > 1:
        errors[name] = ["Parameter hanya boleh diberikan satu kali."]
        return ""
    return values[0] if values else ""


def _positive_integer(
    value: str,
    *,
    name: str,
    default: int,
    maximum: int | None,
    errors: dict[str, list[str]],
) -> int:
    if not value:
        return default
    if not re.fullmatch(r"[0-9]+", value):
        errors[name] = ["Gunakan bilangan bulat positif."]
        return default
    try:
        parsed = int(value)
    except ValueError:
        errors[name] = ["Gunakan bilangan bulat positif."]
        return default
    if parsed < 1 or (maximum is not None and parsed > maximum):
        if maximum is None:
            errors[name] = ["Gunakan bilangan bulat positif."]
        else:
            errors[name] = [f"Gunakan bilangan 1–{maximum}."]
        return default
    return parsed


def _parse_date(value: str, name: str, errors: dict[str, list[str]]) -> date | None:
    if not value:
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        errors[name] = ["Gunakan tanggal berformat YYYY-MM-DD."]
        return None
    if parsed.isoformat() != value:
        errors[name] = ["Gunakan tanggal berformat YYYY-MM-DD."]
        return None
    return parsed


def filter_public_reviews(
    queryset: QuerySet[Review],
    query_params: QueryDict,
) -> tuple[QuerySet[Review], int, int]:
    errors: dict[str, list[str]] = {}
    unknown = set(query_params.keys()) - _FILTER_PARAMETERS
    if unknown:
        errors["non_field_errors"] = ["Filter memuat parameter yang tidak dikenal."]

    values = {
        name: _single_parameter(query_params, name, errors)
        for name in _FILTER_PARAMETERS
    }
    page = _positive_integer(
        values["page"],
        name="page",
        default=1,
        maximum=None,
        errors=errors,
    )
    page_size = _positive_integer(
        values["page_size"],
        name="page_size",
        default=20,
        maximum=100,
        errors=errors,
    )

    query = values["q"].strip()
    if query:
        matches_anonymous_label = query.casefold() in "tamu anonim"
        name_filter = Q(guest_name__icontains=query)
        if matches_anonymous_label:
            name_filter |= Q(guest_name__isnull=True)
        queryset = queryset.filter(name_filter | Q(review_text__icontains=query))

    if values["rating"]:
        rating = values["rating"]
        if rating not in {"1", "2", "3", "4", "5"}:
            errors["rating"] = ["Gunakan bilangan 1–5."]
        else:
            queryset = queryset.filter(rating=int(rating))

    aspect = values["aspect"]
    if aspect and aspect not in Aspect.__members__:
        errors["aspect"] = ["Gunakan kode aspek kanonik."]

    polarity = values["polarity"]
    if polarity and polarity not in Polarity.__members__:
        errors["polarity"] = ["Gunakan kode polaritas kanonik."]
    if polarity == Polarity.TIDAK_DISEBUT.name and not aspect:
        errors["polarity"] = ["Filter TIDAK_DISEBUT memerlukan aspect."]

    complaint: bool | None = None
    if values["complaint"]:
        if values["complaint"] not in {"true", "false"}:
            errors["complaint"] = ["Gunakan true atau false."]
        else:
            complaint = values["complaint"] == "true"

    date_from = _parse_date(values["date_from"], "date_from", errors)
    date_to = _parse_date(values["date_to"], "date_to", errors)
    if date_from is not None and date_to is not None and date_from > date_to:
        errors["date_to"] = ["date_to harus sama atau setelah date_from."]

    if errors:
        raise ReviewFilterError(errors)

    if date_from is not None:
        start = datetime.combine(date_from, time.min).replace(
            tzinfo=ZoneInfo(settings.TIME_ZONE)
        )
        queryset = queryset.filter(reviewed_at__gte=start)
    if date_to is not None:
        try:
            day_after = date_to + timedelta(days=1)
        except OverflowError:
            raise ReviewFilterError(
                {"date_to": ["Tanggal akhir berada di luar rentang yang didukung."]}
            ) from None
        end = datetime.combine(day_after, time.min).replace(
            tzinfo=ZoneInfo(settings.TIME_ZONE)
        )
        queryset = queryset.filter(reviewed_at__lt=end)

    if aspect or polarity or complaint is not None:
        complete_results = (
            AnalysisResult.objects.filter(
                review_id=OuterRef("pk"),
                review_version=OuterRef("version"),
                model_version=settings.MODEL_VERSION,
                schema_version=SCHEMA_VERSION,
            )
            .annotate(aspect_count=Count("aspects"))
            .filter(aspect_count=len(Aspect))
        )
        queryset = queryset.filter(Exists(complete_results))

        matching_aspects = AspectSentiment.objects.filter(
            result__review_id=OuterRef("pk"),
            result__review_version=OuterRef("version"),
            result__model_version=settings.MODEL_VERSION,
        )
        if aspect:
            matching_aspects = matching_aspects.filter(aspect=aspect)
        if polarity:
            matching_aspects = matching_aspects.filter(polarity=polarity)
        elif aspect:
            matching_aspects = matching_aspects.exclude(
                polarity=Polarity.TIDAK_DISEBUT.name
            )
        if aspect or polarity:
            queryset = queryset.filter(Exists(matching_aspects))

        negative_aspects = AspectSentiment.objects.filter(
            result__review_id=OuterRef("pk"),
            result__review_version=OuterRef("version"),
            result__model_version=settings.MODEL_VERSION,
            polarity=Polarity.NEGATIF.name,
        )
        if complaint is True:
            queryset = queryset.filter(Exists(negative_aspects))
        elif complaint is False:
            queryset = queryset.filter(~Exists(negative_aspects))

    return queryset.order_by("-created_at", "id"), page, page_size
