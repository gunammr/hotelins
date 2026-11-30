"""Read-only analytics aggregation for current review results."""

from zoneinfo import ZoneInfo
from typing import TypedDict

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db.models import QuerySet
from django.utils import timezone

from apps.analysis.models import AnalysisJob
from apps.reviews.models import Review
from ml.schema import SCHEMA_VERSION, Aspect, Polarity


POLARITY_NAMES = (
    Polarity.POSITIF.name,
    Polarity.NEGATIF.name,
    Polarity.NETRAL.name,
)


class AnalyticsSummary(TypedDict):
    total_reviews: int
    analyzed_reviews: int
    analysis_counts: dict[str, int]
    coverage_pct: float | None
    average_rating: float | None
    rating_counts: dict[str, int]
    mention_count: int
    polarity_counts: dict[str, int]
    polarity_percentages: dict[str, float | None]
    satisfaction_pct: float | None
    complaint_reviews: int
    complaint_rate_pct: float | None
    urgent_reviews: int


class AspectAnalytics(TypedDict):
    aspect: str
    positive: int
    negative: int
    neutral: int
    not_mentioned: int
    mentioned: int
    positive_pct: float | None
    negative_pct: float | None
    neutral_pct: float | None
    mention_rate_pct: float | None


class TrendMonthAnalytics(TypedDict):
    month: str
    analyzed_reviews: int
    mention_count: int
    polarity_counts: dict[str, int]
    polarity_percentages: dict[str, float | None]


class TrendsAnalytics(TypedDict):
    months: list[TrendMonthAnalytics]
    unknown_date_count: int


class RatingAnalytics(TypedDict):
    rating: int
    review_count: int
    analyzed_reviews: int
    mention_count: int
    polarity_counts: dict[str, int]
    polarity_percentages: dict[str, float | None]


class AnalyticsData(TypedDict):
    summary: AnalyticsSummary
    aspects: list[AspectAnalytics]
    trends: TrendsAnalytics
    by_rating: list[RatingAnalytics]


def _percentage(numerator: int, denominator: int) -> float | None:
    if denominator == 0:
        return None
    return numerator * 100.0 / denominator


def _active_model_version() -> str:
    value = settings.MODEL_VERSION
    if not isinstance(value, str) or not value.strip():
        raise ImproperlyConfigured("MODEL_VERSION must be configured.")
    return value.strip()


def _empty_polarity_counts() -> dict[str, int]:
    return {polarity: 0 for polarity in POLARITY_NAMES}


def _empty_trend_month(month: str) -> TrendMonthAnalytics:
    return {
        "month": month,
        "analyzed_reviews": 0,
        "mention_count": 0,
        "polarity_counts": _empty_polarity_counts(),
        "polarity_percentages": {polarity: None for polarity in POLARITY_NAMES},
    }


def _month_key(year: int, month: int) -> str:
    return f"{year:04d}-{month:02d}"


def _shift_month(year: int, month: int, offset: int) -> tuple[int, int]:
    month_index = year * 12 + month - 1 + offset
    shifted_year, shifted_month = divmod(month_index, 12)
    return shifted_year, shifted_month + 1


def _default_trend_rows() -> dict[str, TrendMonthAnalytics]:
    current = timezone.localtime(timezone.now(), ZoneInfo("Asia/Makassar"))
    months = {}
    for offset in range(-5, 1):
        year, month = _shift_month(current.year, current.month, offset)
        key = _month_key(year, month)
        months[key] = _empty_trend_month(key)
    return months


def get_analytics_data(
    review_queryset: QuerySet[Review] | None = None,
    *,
    selected_aspect: str | None = None,
    filtered_trend_range: bool = False,
) -> AnalyticsData:
    model_version = _active_model_version()
    reviews_queryset = (
        review_queryset if review_queryset is not None else Review.objects.all()
    )
    # One joined SELECT gives PostgreSQL one statement-level snapshot.
    source_rows = list(
        reviews_queryset.order_by().values(
            "id",
            "rating",
            "version",
            "reviewed_at",
            "analysis_job__status",
            "analysis_job__target_review_version",
            "analysis_job__target_model_version",
            "analysis_result__id",
            "analysis_result__review_version",
            "analysis_result__model_version",
            "analysis_result__schema_version",
            "analysis_result__aspects__aspect",
            "analysis_result__aspects__polarity",
        )
    )

    reviews_by_id = {}
    jobs_by_review = {}
    result_review_ids = {}
    aspects_by_result: dict[object, list[tuple[str, str]]] = {}
    for row in source_rows:
        review_id = row["id"]
        reviews_by_id.setdefault(
            review_id,
            {
                "id": review_id,
                "rating": row["rating"],
                "version": row["version"],
                "reviewed_at": row["reviewed_at"],
            },
        )

        if row["analysis_job__status"] is not None:
            jobs_by_review.setdefault(
                review_id,
                {
                    "status": row["analysis_job__status"],
                    "target_review_version": row["analysis_job__target_review_version"],
                    "target_model_version": row["analysis_job__target_model_version"],
                },
            )

        result_id = row["analysis_result__id"]
        if (
            result_id is None
            or row["analysis_result__review_version"] != row["version"]
            or row["analysis_result__model_version"] != model_version
            or row["analysis_result__schema_version"] != SCHEMA_VERSION
            or row["analysis_result__aspects__aspect"] is None
        ):
            continue

        result_review_ids[result_id] = review_id
        aspects_by_result.setdefault(result_id, []).append(
            (
                row["analysis_result__aspects__aspect"],
                row["analysis_result__aspects__polarity"],
            )
        )

    current_results = {}
    expected_aspects = {aspect.name for aspect in Aspect}
    for result_id, review_id in result_review_ids.items():
        rows = aspects_by_result[result_id]
        if (
            len(rows) == len(Aspect)
            and {aspect for aspect, _ in rows} == expected_aspects
        ):
            current_results[review_id] = dict(rows)

    reviews = list(reviews_by_id.values())

    analysis_counts = {
        AnalysisJob.Status.DONE: 0,
        AnalysisJob.Status.PENDING: 0,
        AnalysisJob.Status.PROCESSING: 0,
        AnalysisJob.Status.FAILED: 0,
        "stale": 0,
    }
    rating_counts = {str(rating): 0 for rating in range(1, 6)}
    polarity_counts = {polarity: 0 for polarity in POLARITY_NAMES}
    aspect_counts = {
        aspect.name: {
            "positive": 0,
            "negative": 0,
            "neutral": 0,
            "not_mentioned": 0,
        }
        for aspect in Aspect
    }
    polarity_fields = {
        Polarity.POSITIF.name: "positive",
        Polarity.NEGATIF.name: "negative",
        Polarity.NETRAL.name: "neutral",
    }

    total_rating = 0
    total_mentions = 0
    complaint_reviews = 0
    urgent_reviews = 0
    unknown_date_count = 0
    trend_rows = {} if filtered_trend_range else _default_trend_rows()
    by_rating = {
        rating: {
            "rating": rating,
            "review_count": 0,
            "analyzed_reviews": 0,
            "mention_count": 0,
            "polarity_counts": _empty_polarity_counts(),
        }
        for rating in range(1, 6)
    }

    for review in reviews:
        review_id = review["id"]
        rating = review["rating"]
        version = review["version"]
        reviewed_at = review["reviewed_at"]
        rating_counts[str(rating)] += 1
        total_rating += rating
        by_rating[rating]["review_count"] += 1

        month_key = None
        if reviewed_at is None:
            unknown_date_count += 1
        else:
            local_date = timezone.localtime(reviewed_at, ZoneInfo("Asia/Makassar"))
            month_key = _month_key(local_date.year, local_date.month)
            if filtered_trend_range:
                trend_rows.setdefault(month_key, _empty_trend_month(month_key))

        result_aspects = current_results.get(review_id)
        if result_aspects is None:
            job = jobs_by_review.get(review_id)
            if (
                job is not None
                and job["target_review_version"] == version
                and job["target_model_version"] == model_version
                and job["status"]
                in (
                    AnalysisJob.Status.PENDING,
                    AnalysisJob.Status.PROCESSING,
                    AnalysisJob.Status.FAILED,
                )
            ):
                analysis_counts[job["status"]] += 1
            else:
                analysis_counts["stale"] += 1
            continue

        analysis_counts[AnalysisJob.Status.DONE] += 1
        by_rating[rating]["analyzed_reviews"] += 1
        has_negative = False
        for aspect, polarity in result_aspects.items():
            if polarity == Polarity.TIDAK_DISEBUT.name:
                aspect_counts[aspect]["not_mentioned"] += 1
                continue

            field = polarity_fields[polarity]
            aspect_counts[aspect][field] += 1
            if polarity == Polarity.NEGATIF.name:
                has_negative = True

        summary_aspects = (
            result_aspects.items()
            if selected_aspect is None
            else ((selected_aspect, result_aspects[selected_aspect]),)
        )
        for _, polarity in summary_aspects:
            if polarity == Polarity.TIDAK_DISEBUT.name:
                continue
            polarity_counts[polarity] += 1
            total_mentions += 1
            by_rating[rating]["polarity_counts"][polarity] += 1
            by_rating[rating]["mention_count"] += 1

        trend_row = trend_rows.get(month_key)
        if trend_row is not None:
            trend_row["analyzed_reviews"] += 1
            for _, polarity in summary_aspects:
                if polarity == Polarity.TIDAK_DISEBUT.name:
                    continue
                trend_row["polarity_counts"][polarity] += 1
                trend_row["mention_count"] += 1

        if has_negative:
            complaint_reviews += 1
            if rating <= 2:
                urgent_reviews += 1

    analyzed_reviews = analysis_counts[AnalysisJob.Status.DONE]
    aspect_rows: list[AspectAnalytics] = []
    for aspect in Aspect:
        counts = aspect_counts[aspect.name]
        mentioned = counts["positive"] + counts["negative"] + counts["neutral"]
        aspect_rows.append(
            {
                "aspect": aspect.name,
                **counts,
                "mentioned": mentioned,
                "positive_pct": _percentage(counts["positive"], mentioned),
                "negative_pct": _percentage(counts["negative"], mentioned),
                "neutral_pct": _percentage(counts["neutral"], mentioned),
                "mention_rate_pct": _percentage(mentioned, analyzed_reviews),
            }
        )

    summary: AnalyticsSummary = {
        "total_reviews": len(reviews),
        "analyzed_reviews": analyzed_reviews,
        "analysis_counts": analysis_counts,
        "coverage_pct": _percentage(analyzed_reviews, len(reviews)),
        "average_rating": (total_rating / len(reviews) if reviews else None),
        "rating_counts": rating_counts,
        "mention_count": total_mentions,
        "polarity_counts": polarity_counts,
        "polarity_percentages": {
            polarity: _percentage(count, total_mentions)
            for polarity, count in polarity_counts.items()
        },
        "satisfaction_pct": _percentage(
            polarity_counts[Polarity.POSITIF.name],
            total_mentions,
        ),
        "complaint_reviews": complaint_reviews,
        "complaint_rate_pct": _percentage(complaint_reviews, analyzed_reviews),
        "urgent_reviews": urgent_reviews,
    }
    for rating_row in by_rating.values():
        rating_row["polarity_percentages"] = {
            polarity: _percentage(count, rating_row["mention_count"])
            for polarity, count in rating_row["polarity_counts"].items()
        }
    trend_months = sorted(trend_rows)
    for trend_row in trend_rows.values():
        trend_row["polarity_percentages"] = {
            polarity: _percentage(count, trend_row["mention_count"])
            for polarity, count in trend_row["polarity_counts"].items()
        }

    return {
        "summary": summary,
        "aspects": aspect_rows,
        "trends": {
            "months": [trend_rows[month] for month in trend_months],
            "unknown_date_count": unknown_date_count,
        },
        "by_rating": [by_rating[rating] for rating in range(1, 6)],
    }
