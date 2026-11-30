import uuid
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


def default_import_expiry():
    return timezone.now() + timedelta(hours=24)


class ImportBatch(models.Model):
    class State(models.TextChoices):
        PREVIEW = "preview", "Preview"
        COMMITTED = "committed", "Committed"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    uploader = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="review_import_batches",
    )
    filename = models.CharField(max_length=255)
    file_hash = models.CharField(max_length=64)
    state = models.CharField(
        max_length=16,
        choices=State.choices,
        default=State.PREVIEW,
    )
    total_rows = models.PositiveIntegerField(default=0)
    accepted = models.PositiveIntegerField(default=0)
    duplicate = models.PositiveIntegerField(default=0)
    invalid = models.PositiveIntegerField(default=0)
    error_summary = models.JSONField(default=list)
    commit_token = models.UUIDField(default=uuid.uuid4, unique=True)
    mapping = models.JSONField(default=dict)
    preview_data = models.JSONField(default=list)
    expires_at = models.DateTimeField(default=default_import_expiry)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(state__in=("preview", "committed", "rejected")),
                name="import_batch_state_valid",
            ),
        ]


class Review(models.Model):
    class SourceType(models.TextChoices):
        WEB = "web", "Web"
        IMPORT = "import", "Import"
        ADMIN = "admin", "Admin"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hotel = models.ForeignKey(
        "hotels.Hotel",
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    guest_name = models.CharField(max_length=100, null=True, blank=True)
    rating = models.PositiveSmallIntegerField()
    review_text = models.TextField()
    source_type = models.CharField(max_length=16, choices=SourceType.choices)
    source_review_id = models.CharField(max_length=255, null=True, blank=True)
    imported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="imported_reviews",
    )
    import_batch = models.ForeignKey(
        ImportBatch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviews",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    version = models.PositiveIntegerField(default=1)
    dedup_key = models.CharField(max_length=64, null=True, blank=True, unique=True)

    class Meta:
        ordering = ("-created_at", "id")
        indexes = [
            models.Index(
                fields=("hotel", "reviewed_at"),
                name="review_hotel_reviewed_idx",
            ),
            models.Index(fields=("rating",), name="review_rating_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(rating__gte=1, rating__lte=5),
                name="review_rating_1_5",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="review_version_positive",
            ),
            models.CheckConstraint(
                condition=Q(source_type__in=("web", "import", "admin")),
                name="review_source_type_valid",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.rating}/5 - {self.guest_name or 'Tamu anonim'}"


class SubmissionReceipt(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    idempotency_key = models.UUIDField(unique=True)
    payload_hash = models.CharField(max_length=64)
    review = models.ForeignKey(
        Review,
        on_delete=models.CASCADE,
        related_name="submission_receipts",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(payload_hash__regex=r"^[0-9a-f]{64}$"),
                name="submission_payload_hash_valid",
            ),
        ]
