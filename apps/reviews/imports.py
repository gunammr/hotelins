import csv
import hashlib
import io
import json
import re
import unicodedata
import uuid
from datetime import date, datetime, time, timedelta, timezone as datetime_timezone
from pathlib import Path
from typing import BinaryIO
from zoneinfo import ZoneInfo

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.analysis.models import AnalysisJob
from apps.hotels.models import Hotel
from apps.reviews.models import ImportBatch, Review
from apps.reviews.presentation import analysis_status
from apps.reviews.services import create_review
from apps.reviews.validation import ReviewValidationError, validate_review_input

IMPORT_PREVIEW_TTL = timedelta(hours=24)
IMPORT_FIELDS = {
    "text",
    "rating",
    "guest_name",
    "reviewed_at",
    "source_review_id",
    "hotel",
}
LABEL_HEADER_WORDS = (
    "label",
    "sentiment",
    "polarity",
    "aspect",
    "gold",
    "sentimen",
    "aspek",
)


class ImportRequestError(ValueError):
    def __init__(
        self,
        code: str,
        message: str,
        *,
        status: int = 400,
        field: str = "file",
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.field = field


class ImportBatchNotFound(Exception):
    pass


def _read_upload(upload: BinaryIO) -> tuple[bytes, str]:
    max_bytes = settings.IMPORT_MAX_BYTES
    filename = Path(getattr(upload, "name", "")).name
    suffix = Path(filename).suffix.casefold()
    if suffix not in {".csv", ".json", ".jsonl"}:
        raise ImportRequestError(
            "unsupported_format",
            "Gunakan file CSV, JSON, atau JSONL.",
        )
    size = getattr(upload, "size", None)
    if size is not None and size > max_bytes:
        raise ImportRequestError(
            "file_too_large",
            f"Ukuran file maksimal {max_bytes} byte.",
            status=413,
        )
    content = upload.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise ImportRequestError(
            "file_too_large",
            f"Ukuran file maksimal {max_bytes} byte.",
            status=413,
        )
    if not content:
        raise ImportRequestError("empty_file", "File tidak boleh kosong.")
    return content, suffix


def _parse_records(
    content: bytes, suffix: str
) -> tuple[list[str], list[dict[str, object]]]:
    max_rows = settings.IMPORT_MAX_ROWS
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ImportRequestError(
            "invalid_encoding",
            "File harus menggunakan encoding UTF-8.",
        ) from None

    if suffix == ".csv":
        try:
            reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
            headers = reader.fieldnames or []
            if not headers or any(
                not header or not header.strip() for header in headers
            ):
                raise ImportRequestError("invalid_headers", "Header CSV tidak valid.")
            if len(set(headers)) != len(headers):
                raise ImportRequestError("duplicate_headers", "Header CSV harus unik.")
            records = []
            for record in reader:
                if record == {}:
                    continue
                if None in record or any(value is None for value in record.values()):
                    records.append({"__row_shape_invalid__": True, **record})
                else:
                    records.append(record)
                if len(records) > max_rows:
                    raise ImportRequestError(
                        "too_many_rows",
                        f"Jumlah baris maksimal {max_rows}.",
                        status=413,
                    )
        except csv.Error:
            raise ImportRequestError(
                "malformed_file", "Struktur CSV tidak valid."
            ) from None
        return headers, records

    if suffix == ".json":
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            raise ImportRequestError(
                "malformed_file", "Struktur JSON tidak valid."
            ) from None
        if not isinstance(parsed, list) or any(
            not isinstance(row, dict) for row in parsed
        ):
            raise ImportRequestError(
                "invalid_structure",
                "JSON harus berupa array objek.",
            )
        records = parsed
        headers = list(dict.fromkeys(key for row in records for key in row))
    else:
        records = []
        for line_number, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            try:
                parsed_row = json.loads(line)
            except json.JSONDecodeError:
                raise ImportRequestError(
                    "malformed_file",
                    f"JSONL tidak valid pada baris {line_number}.",
                ) from None
            if not isinstance(parsed_row, dict):
                raise ImportRequestError(
                    "invalid_structure",
                    f"Setiap baris JSONL harus berupa objek (baris {line_number}).",
                )
            records.append(parsed_row)
            if len(records) > max_rows:
                raise ImportRequestError(
                    "too_many_rows",
                    f"Jumlah baris maksimal {max_rows}.",
                    status=413,
                )
        headers = list(dict.fromkeys(key for row in records for key in row))

    if len(records) > max_rows:
        raise ImportRequestError(
            "too_many_rows",
            f"Jumlah baris maksimal {max_rows}.",
            status=413,
        )
    if not headers:
        raise ImportRequestError("empty_file", "File tidak berisi kolom atau baris.")
    return headers, records


def _validate_mapping(mapping: object, headers: list[str]) -> dict[str, str]:
    if not isinstance(mapping, dict) or any(
        not isinstance(key, str) or not isinstance(value, str)
        for key, value in mapping.items()
    ):
        raise ImportRequestError(
            "invalid_mapping",
            "Mapping harus berupa objek field ke nama kolom.",
            field="mapping",
        )
    if set(mapping) - IMPORT_FIELDS:
        raise ImportRequestError(
            "invalid_mapping",
            "Mapping memuat field yang tidak didukung.",
            field="mapping",
        )
    if not {"text", "rating"}.issubset(mapping):
        raise ImportRequestError(
            "invalid_mapping",
            "Mapping wajib berisi text dan rating.",
            field="mapping",
        )
    values = list(mapping.values())
    if len(values) != len(set(values)) or any(value not in headers for value in values):
        raise ImportRequestError(
            "invalid_mapping",
            "Setiap field harus dipetakan ke kolom yang tersedia dan unik.",
            field="mapping",
        )
    return dict(mapping)


def _normalise(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _dedup_key(
    hotel_id: uuid.UUID,
    text: str,
    rating: int,
    reviewed_at: datetime | None,
    source_review_id: str | None,
) -> str:
    if source_review_id:
        identity = f"{hotel_id}|import|id:{_normalise(source_review_id)}"
    else:
        reviewed_identity = (
            reviewed_at.astimezone(datetime_timezone.utc).isoformat()
            if reviewed_at
            else "unknown"
        )
        identity = (
            f"{hotel_id}|import|text:{_normalise(text)}|rating:{rating}|"
            f"reviewed_at:{reviewed_identity}"
        )
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def _parse_reviewed_at(value: object) -> datetime | None:
    if value is None or value == "":
        return None
    if not isinstance(value, (str, date, datetime)):
        raise ValueError("Tanggal ulasan harus berupa tanggal ISO 8601.")
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, date):
        parsed = datetime.combine(value, time.min)
    else:
        normalized = value.strip()
        try:
            parsed = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("Tanggal ulasan harus berupa tanggal ISO 8601.") from None
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, ZoneInfo(settings.TIME_ZONE))
    return parsed


def _parse_row(
    row: dict[str, object],
    mapping: dict[str, str],
    hotel: Hotel,
) -> tuple[dict[str, object] | None, tuple[str, str] | None]:
    if row.get("__row_shape_invalid__"):
        return None, ("invalid_columns", "Jumlah kolom baris tidak sesuai header.")

    raw_rating = row.get(mapping["rating"])
    if type(raw_rating) is int:
        rating = raw_rating
    elif isinstance(raw_rating, str) and re.fullmatch(r"[1-5]", raw_rating.strip()):
        rating = int(raw_rating.strip())
    else:
        return None, ("invalid_rating", "Rating harus bilangan bulat 1–5.")

    raw_text = row.get(mapping["text"])
    if not isinstance(raw_text, str):
        return None, ("invalid_text", "Teks ulasan harus berupa teks.")

    guest_name = row.get(mapping["guest_name"]) if "guest_name" in mapping else None
    if guest_name is not None and not isinstance(guest_name, str):
        return None, ("invalid_guest_name", "Nama tamu harus berupa teks.")

    source_review_id = (
        row.get(mapping["source_review_id"]) if "source_review_id" in mapping else None
    )
    if source_review_id is not None:
        if not isinstance(source_review_id, str):
            source_review_id = str(source_review_id)
        source_review_id = source_review_id.strip() or None
        if source_review_id is not None and len(source_review_id) > 255:
            return None, (
                "invalid_source_review_id",
                "ID sumber maksimal 255 karakter.",
            )

    if "hotel" in mapping:
        source_hotel = row.get(mapping["hotel"])
        if source_hotel not in (None, "") and str(
            source_hotel
        ).strip().casefold() not in {
            hotel.name.strip().casefold(),
            str(hotel.pk).casefold(),
        }:
            return None, ("hotel_mismatch", "Hotel pada baris tidak cocok.")

    try:
        reviewed_at = _parse_reviewed_at(
            row.get(mapping["reviewed_at"]) if "reviewed_at" in mapping else None
        )
        validated = validate_review_input(
            {"rating": rating, "text": raw_text, "guest_name": guest_name}
        )
    except (ValueError, ReviewValidationError) as exc:
        fields = exc.fields if isinstance(exc, ReviewValidationError) else None
        if fields:
            field = next(iter(fields))
            return None, (f"invalid_{field}", fields[field][0])
        return None, ("invalid_reviewed_at", str(exc))

    normalized_id = source_review_id or None
    return {
        "rating": validated.rating,
        "text": validated.text,
        "guest_name": validated.guest_name,
        "reviewed_at": reviewed_at.isoformat() if reviewed_at else None,
        "source_review_id": normalized_id,
        "dedup_key": _dedup_key(
            hotel.pk,
            validated.text,
            validated.rating,
            reviewed_at,
            normalized_id,
        ),
    }, None


def create_import_preview(
    *, uploader: AbstractBaseUser, upload: BinaryIO, mapping: object
) -> tuple[ImportBatch, list[str]]:
    purge_expired_import_previews()
    content, suffix = _read_upload(upload)
    headers, records = _parse_records(content, suffix)
    normalized_mapping = _validate_mapping(mapping, headers)
    try:
        hotel = Hotel.objects.get(singleton_key=1)
    except Hotel.DoesNotExist:
        raise ImportRequestError(
            "hotel_unavailable",
            "Data hotel belum tersedia.",
            status=503,
            field="hotel",
        ) from None

    candidates: list[dict[str, object]] = []
    errors: list[dict[str, object]] = []
    parsed_rows: list[tuple[int, dict[str, object]]] = []
    for row_number, record in enumerate(records, start=2 if suffix == ".csv" else 1):
        data, error = _parse_row(record, normalized_mapping, hotel)
        if error is not None:
            errors.append({"row": row_number, "code": error[0], "message": error[1]})
        elif data is not None:
            parsed_rows.append((row_number, data))

    mixed_hotel = any(error["code"] == "hotel_mismatch" for error in errors)
    duplicate = 0
    if mixed_hotel:
        errors.extend(
            {
                "row": row_number,
                "code": "mixed_hotel_file",
                "message": "Seluruh file ditolak karena memuat hotel yang berbeda.",
            }
            for row_number, _ in parsed_rows
        )
        parsed_rows = []
        batch_state = ImportBatch.State.REJECTED
        invalid = len(records)
    else:
        existing_keys = set(
            Review.objects.filter(
                dedup_key__in=[data["dedup_key"] for _, data in parsed_rows]
            ).values_list("dedup_key", flat=True)
        )
        seen_keys: set[str] = set()
        for row_number, data in parsed_rows:
            dedup_key = str(data["dedup_key"])
            if dedup_key in existing_keys or dedup_key in seen_keys:
                duplicate += 1
                errors.append(
                    {
                        "row": row_number,
                        "code": "duplicate",
                        "message": "Ulasan terdeteksi sebagai duplikat.",
                    }
                )
                continue
            seen_keys.add(dedup_key)
            candidates.append({"row": row_number, **data})
        invalid = len(errors) - duplicate
        batch_state = ImportBatch.State.PREVIEW

    label_headers = [
        header
        for header in headers
        if header not in normalized_mapping.values()
        and any(word in header.casefold() for word in LABEL_HEADER_WORDS)
    ]
    batch = ImportBatch.objects.create(
        uploader=uploader,
        filename=Path(getattr(upload, "name", "reviews")).name[:255],
        file_hash=hashlib.sha256(content).hexdigest(),
        total_rows=len(records),
        state=batch_state,
        accepted=len(candidates),
        duplicate=duplicate,
        invalid=invalid,
        error_summary=errors,
        mapping=normalized_mapping,
        preview_data=candidates,
        expires_at=timezone.now() + IMPORT_PREVIEW_TTL,
    )
    return batch, label_headers


def commit_import_batch(
    *,
    batch_id: uuid.UUID,
    uploader: AbstractBaseUser,
    commit_token: uuid.UUID,
    mapping: object,
    hotel_id: str,
) -> tuple[ImportBatch, bool]:
    expired = False
    with transaction.atomic():
        batch = (
            ImportBatch.objects.select_for_update()
            .filter(pk=batch_id, uploader=uploader)
            .first()
        )
        if batch is None:
            raise ImportBatchNotFound
        if batch.commit_token != commit_token:
            raise ImportRequestError(
                "invalid_commit_token",
                "Token commit tidak valid.",
                status=409,
                field="commit_token",
            )
        if mapping != batch.mapping:
            raise ImportRequestError(
                "mapping_changed",
                "Mapping commit harus sama dengan mapping preview.",
                status=409,
                field="mapping",
            )
        hotel = Hotel.objects.filter(singleton_key=1).first()
        if hotel is None:
            raise ImportRequestError(
                "hotel_unavailable",
                "Data hotel belum tersedia.",
                status=503,
                field="hotel_id",
            )
        if str(hotel.pk) != str(hotel_id):
            raise ImportRequestError(
                "hotel_confirmation_required",
                "Konfirmasi harus menunjuk hotel aktif.",
                status=400,
                field="hotel_id",
            )
        if batch.state == ImportBatch.State.COMMITTED:
            return batch, True
        if batch.state != ImportBatch.State.PREVIEW:
            raise ImportRequestError(
                "batch_not_committable",
                "Batch ini tidak dapat di-commit.",
                status=409,
            )
        if batch.expires_at <= timezone.now():
            batch.state = ImportBatch.State.REJECTED
            batch.preview_data = []
            batch.save(update_fields=("state", "preview_data", "updated_at"))
            expired = True
        else:
            accepted = 0
            duplicate = batch.duplicate
            errors = list(batch.error_summary)
            for item in batch.preview_data:
                reviewed_at = (
                    datetime.fromisoformat(item["reviewed_at"])
                    if item["reviewed_at"]
                    else None
                )
                try:
                    with transaction.atomic():
                        create_review(
                            {
                                "rating": item["rating"],
                                "text": item["text"],
                                "guest_name": item["guest_name"],
                            },
                            source_type=Review.SourceType.IMPORT,
                            reviewed_at=reviewed_at,
                            imported_by=uploader,
                            import_batch=batch,
                            source_review_id=item["source_review_id"],
                            dedup_key=item["dedup_key"],
                        )
                except IntegrityError:
                    if not Review.objects.filter(dedup_key=item["dedup_key"]).exists():
                        raise
                    duplicate += 1
                    errors.append(
                        {
                            "row": item["row"],
                            "code": "duplicate",
                            "message": "Ulasan sudah diimpor oleh proses lain.",
                        }
                    )
                else:
                    accepted += 1
            batch.state = ImportBatch.State.COMMITTED
            batch.accepted = accepted
            batch.duplicate = duplicate
            batch.error_summary = errors
            batch.preview_data = []
            batch.save(
                update_fields=(
                    "state",
                    "accepted",
                    "duplicate",
                    "error_summary",
                    "preview_data",
                    "updated_at",
                )
            )
    if expired:
        raise ImportRequestError(
            "preview_expired",
            "Preview sudah kedaluwarsa; unggah file kembali.",
            status=409,
        )
    return batch, False


def _review_status(review: Review) -> str:
    return analysis_status(review)


def purge_expired_import_previews() -> int:
    return ImportBatch.objects.filter(
        state=ImportBatch.State.PREVIEW,
        expires_at__lte=timezone.now(),
    ).update(
        state=ImportBatch.State.REJECTED,
        preview_data=[],
        updated_at=timezone.now(),
    )


def import_batch_data(
    batch: ImportBatch, *, include_token: bool = False
) -> dict[str, object]:
    reviews = list(
        Review.objects.filter(import_batch=batch)
        .select_related("analysis_job", "analysis_result")
        .prefetch_related("analysis_result__aspects")
    )
    analysis_counts = {
        AnalysisJob.Status.PENDING: 0,
        AnalysisJob.Status.PROCESSING: 0,
        AnalysisJob.Status.DONE: 0,
        AnalysisJob.Status.FAILED: 0,
        "stale": 0,
    }
    for review in reviews:
        analysis_counts[_review_status(review)] += 1
    data: dict[str, object] = {
        "batch_id": str(batch.pk),
        "state": batch.state,
        "total_rows": batch.total_rows,
        "accepted": batch.accepted,
        "duplicate": batch.duplicate,
        "invalid": batch.invalid,
        "errors": batch.error_summary,
        "analysis_counts": analysis_counts,
        "deleted_reviews": (
            max(batch.accepted - len(reviews), 0)
            if batch.state == ImportBatch.State.COMMITTED
            else 0
        ),
    }
    if include_token:
        data["warnings"] = [
            {
                "row": item["row"],
                "code": "dedup_collision_possible",
                "message": (
                    "Tanpa ID sumber dan tanggal, teks sama dapat berasal dari tamu berbeda."
                ),
            }
            for item in batch.preview_data
            if not item["source_review_id"] and not item["reviewed_at"]
        ]
        data["commit_token"] = str(batch.commit_token)
        data["expires_at"] = batch.expires_at.isoformat()
        data["mapping"] = batch.mapping
    return data
