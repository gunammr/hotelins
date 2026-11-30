import csv
from collections.abc import Iterable
from typing import TextIO

from apps.analysis.models import ASPECT_CODES
from apps.reviews.models import Review
from apps.reviews.presentation import admin_review_data

EXPORT_FIELDS = (
    "id",
    "guest_name",
    "rating",
    "text",
    "reviewed_at",
    "created_at",
    "source_type",
    "source_review_id",
    "version",
    "analysis_status",
    "analysis_error_code",
    "model_version",
    *(f"aspect_{code}" for code in ASPECT_CODES),
)
TEXT_FIELDS = {"guest_name", "text", "source_review_id"}


def export_review_data(reviews: Iterable[Review]) -> list[dict[str, object]]:
    rows = []
    for review in reviews:
        data = admin_review_data(review)
        analysis = data["analysis"]
        aspects = (
            {item["aspect"]: item["polarity"] for item in analysis["aspects"]}
            if analysis is not None
            else {}
        )
        row = {field: data.get(field) for field in EXPORT_FIELDS}
        row["model_version"] = (
            analysis["model_version"] if analysis is not None else None
        )
        for aspect_code, polarity in aspects.items():
            row[f"aspect_{aspect_code}"] = polarity
        rows.append(row)
    return rows


def _safe_spreadsheet_text(value: object) -> object:
    if not isinstance(value, str):
        return value
    stripped = value.lstrip(" \t\r\n")
    if value.startswith(("\t", "\r")) or stripped.startswith(("=", "+", "-", "@")):
        return f"'{value}"
    return value


def write_csv(rows: list[dict[str, object]], output: TextIO) -> None:
    writer = csv.DictWriter(output, fieldnames=EXPORT_FIELDS, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {
                key: _safe_spreadsheet_text(value) if key in TEXT_FIELDS else value
                for key, value in row.items()
            }
        )
