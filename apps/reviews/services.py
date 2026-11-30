import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import datetime

from django.db import IntegrityError, transaction
from django.db.models import Model
from django.utils import timezone

from apps.analysis.models import AnalysisResult
from apps.analysis.services import enqueue_review
from apps.hotels.models import Hotel
from apps.reviews.models import ImportBatch, Review, SubmissionReceipt
from apps.reviews.validation import (
    ReviewInput,
    ReviewValidationError,
    validate_review_input,
)


class IdempotencyConflict(Exception):
    pass


class ReviewVersionConflict(Exception):
    pass


@dataclass(frozen=True)
class CreateReviewResult:
    review: Review
    replayed: bool


def _payload_hash(data: ReviewInput) -> str:
    canonical = json.dumps(
        {
            "guest_name": data.guest_name,
            "rating": data.rating,
            "text": data.text,
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _resolve_receipt(
    receipt: SubmissionReceipt,
    payload_hash: str,
) -> CreateReviewResult:
    if receipt.payload_hash != payload_hash:
        raise IdempotencyConflict
    return CreateReviewResult(review=receipt.review, replayed=True)


@transaction.atomic
def _create_review_transaction(
    *,
    data: ReviewInput,
    payload_hash: str,
    idempotency_key: uuid.UUID | None,
    source_type: str,
    reviewed_at: datetime | None,
    imported_by: Model | None,
    import_batch: ImportBatch | None,
    source_review_id: str | None,
    dedup_key: str | None,
) -> CreateReviewResult:
    if idempotency_key is not None:
        receipt = (
            SubmissionReceipt.objects.select_for_update()
            .select_related("review")
            .filter(idempotency_key=idempotency_key)
            .first()
        )
        if receipt is not None:
            return _resolve_receipt(receipt, payload_hash)

    hotel = Hotel.objects.get(singleton_key=1)
    if source_type == Review.SourceType.WEB and reviewed_at is None:
        reviewed_at = timezone.now()
    review = Review.objects.create(
        hotel=hotel,
        guest_name=data.guest_name,
        rating=data.rating,
        review_text=data.text,
        source_type=source_type,
        source_review_id=source_review_id,
        imported_by=imported_by,
        import_batch=import_batch,
        reviewed_at=reviewed_at,
        dedup_key=dedup_key,
    )
    enqueue_review(review)
    if idempotency_key is not None:
        SubmissionReceipt.objects.create(
            idempotency_key=idempotency_key,
            payload_hash=payload_hash,
            review=review,
        )
    return CreateReviewResult(review=review, replayed=False)


def create_review(
    payload: object,
    *,
    idempotency_key: uuid.UUID | None = None,
    source_type: str = Review.SourceType.WEB,
    reviewed_at: datetime | None = None,
    imported_by: Model | None = None,
    import_batch: ImportBatch | None = None,
    source_review_id: str | None = None,
    dedup_key: str | None = None,
) -> CreateReviewResult:
    data = validate_review_input(payload)
    if source_type not in Review.SourceType.values:
        raise ReviewValidationError(
            {"source_type": ["Jenis sumber ulasan tidak valid."]}
        )
    if source_type == Review.SourceType.WEB and idempotency_key is None:
        raise ReviewValidationError(
            {"idempotency_key": ["Kunci idempotensi wajib diisi."]}
        )

    payload_hash = _payload_hash(data)
    try:
        return _create_review_transaction(
            data=data,
            payload_hash=payload_hash,
            idempotency_key=idempotency_key,
            source_type=source_type,
            reviewed_at=reviewed_at,
            imported_by=imported_by,
            import_batch=import_batch,
            source_review_id=source_review_id,
            dedup_key=dedup_key,
        )
    except IntegrityError:
        if idempotency_key is None:
            raise
        receipt = (
            SubmissionReceipt.objects.select_related("review")
            .filter(idempotency_key=idempotency_key)
            .first()
        )
        if receipt is None:
            raise
        return _resolve_receipt(receipt, payload_hash)


def update_review(
    review_id: uuid.UUID,
    payload: object,
    *,
    expected_version: int,
) -> tuple[Review, bool]:
    data = validate_review_input(payload)
    if type(expected_version) is not int or expected_version < 1:
        raise ReviewValidationError(
            {"version": ["Versi ulasan wajib berupa bilangan bulat positif."]}
        )

    with transaction.atomic():
        review = Review.objects.select_for_update().get(pk=review_id)
        if review.version != expected_version:
            raise ReviewVersionConflict

        updated_fields: dict[str, int | str | None] = {
            "guest_name": data.guest_name,
            "rating": data.rating,
            "review_text": data.text,
        }
        changed = any(
            getattr(review, field) != value for field, value in updated_fields.items()
        )
        if not changed:
            return review, False

        for field, value in updated_fields.items():
            setattr(review, field, value)
        review.version += 1
        review.save(
            update_fields=(
                "guest_name",
                "rating",
                "review_text",
                "version",
                "updated_at",
            )
        )
        AnalysisResult.objects.filter(review=review).delete()
        enqueue_review(review)
        return review, True


def delete_review(
    review_id: uuid.UUID,
    *,
    expected_version: int | None = None,
) -> None:
    with transaction.atomic():
        review = Review.objects.select_for_update().get(pk=review_id)
        if expected_version is not None and review.version != expected_version:
            raise ReviewVersionConflict
        review.delete()
