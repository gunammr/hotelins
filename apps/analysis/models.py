import uuid

from django.db import models
from django.db.models import Q

from ml.schema import Aspect, Polarity, SCHEMA_VERSION


ASPECT_CHOICES = [(aspect.name, aspect.name) for aspect in Aspect]
POLARITY_CHOICES = [(polarity.name, polarity.name) for polarity in Polarity]
ASPECT_CODES = tuple(aspect.name for aspect in Aspect)
POLARITY_CODES = tuple(polarity.name for polarity in Polarity)


class AnalysisJob(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        DONE = "done", "Done"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    review = models.OneToOneField(
        "reviews.Review",
        on_delete=models.CASCADE,
        related_name="analysis_job",
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
    )
    target_review_version = models.PositiveIntegerField()
    target_model_version = models.CharField(max_length=100)
    attempts = models.PositiveSmallIntegerField(default=0)
    available_at = models.DateTimeField()
    locked_at = models.DateTimeField(null=True, blank=True)
    claim_token = models.UUIDField(null=True, blank=True)
    error_code = models.CharField(max_length=100, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(
                fields=("status", "available_at"),
                name="analysis_job_status_time_idx",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=("pending", "processing", "done", "failed")),
                name="analysis_job_status_valid",
            ),
            models.CheckConstraint(
                condition=Q(target_review_version__gte=1),
                name="analysis_job_version_positive",
            ),
            models.CheckConstraint(
                condition=Q(target_model_version__gt=""),
                name="analysis_job_model_version",
            ),
        ]


class AnalysisResult(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    review = models.OneToOneField(
        "reviews.Review",
        on_delete=models.CASCADE,
        related_name="analysis_result",
    )
    review_version = models.PositiveIntegerField()
    model_version = models.CharField(max_length=100)
    schema_version = models.CharField(max_length=16, default=SCHEMA_VERSION)
    processed_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(review_version__gte=1),
                name="analysis_result_version_positive",
            ),
            models.CheckConstraint(
                condition=Q(model_version__gt=""),
                name="analysis_result_model_version",
            ),
        ]


class AspectSentiment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    result = models.ForeignKey(
        AnalysisResult,
        on_delete=models.CASCADE,
        related_name="aspects",
    )
    aspect = models.CharField(max_length=32, choices=ASPECT_CHOICES)
    polarity = models.CharField(max_length=16, choices=POLARITY_CHOICES)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("result", "aspect"),
                name="analysis_result_aspect_unique",
            ),
            models.CheckConstraint(
                condition=Q(aspect__in=ASPECT_CODES),
                name="aspect_code_valid",
            ),
            models.CheckConstraint(
                condition=Q(polarity__in=POLARITY_CODES),
                name="polarity_code_valid",
            ),
        ]
        indexes = [
            models.Index(
                fields=("aspect", "polarity"),
                name="aspect_polarity_idx",
            ),
        ]
