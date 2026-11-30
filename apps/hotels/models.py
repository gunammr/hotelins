import uuid

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Q

from apps.hotels.assets import validate_hotel_image_asset_key


def validate_amenities(value: object) -> None:
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item.strip() for item in value
    ):
        raise ValidationError("Amenities harus berupa daftar teks yang tidak kosong.")


class Hotel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    singleton_key = models.PositiveSmallIntegerField(default=1, editable=False)
    name = models.CharField(max_length=200)
    tagline = models.CharField(max_length=240, blank=True)
    description = models.TextField(blank=True)
    address = models.TextField(blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=32, blank=True)
    star_level = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    established_year = models.PositiveSmallIntegerField(null=True, blank=True)
    total_rooms = models.PositiveIntegerField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("singleton_key",),
                name="hotel_singleton_key_uniq",
            ),
            models.CheckConstraint(
                condition=Q(singleton_key=1),
                name="hotel_singleton_key_is_one",
            ),
            models.CheckConstraint(
                condition=Q(star_level__isnull=True)
                | Q(star_level__gte=1, star_level__lte=5),
                name="hotel_star_level_1_5",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Facility(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hotel = models.ForeignKey(
        Hotel,
        on_delete=models.CASCADE,
        related_name="facilities",
    )
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    icon_key = models.CharField(
        max_length=40,
        blank=True,
        validators=[
            RegexValidator(
                regex=r"\A[a-z0-9]+(?:-[a-z0-9]+)*\Z",
                message="Kunci ikon hanya boleh memakai huruf kecil, angka, dan tanda hubung.",
            )
        ],
    )
    active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("sort_order", "name")

    def __str__(self) -> str:
        return self.name


class RoomType(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hotel = models.ForeignKey(
        Hotel,
        on_delete=models.CASCADE,
        related_name="room_types",
    )
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    capacity = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )
    area_m2 = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0.01)],
    )
    bed_info = models.CharField(max_length=120, blank=True)
    floor_info = models.CharField(max_length=120, blank=True)
    amenities = models.JSONField(default=list, validators=[validate_amenities])
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("sort_order", "name")
        constraints = [
            models.UniqueConstraint(
                fields=("hotel", "name"),
                name="room_hotel_name_uniq",
            ),
            models.CheckConstraint(
                condition=Q(capacity__gte=1),
                name="room_capacity_positive",
            ),
            models.CheckConstraint(
                condition=Q(area_m2__isnull=True) | Q(area_m2__gt=0),
                name="room_area_positive",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class HotelImage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hotel = models.ForeignKey(
        Hotel,
        on_delete=models.CASCADE,
        related_name="images",
    )
    room_type = models.ForeignKey(
        RoomType,
        on_delete=models.SET_NULL,
        related_name="images",
        null=True,
        blank=True,
    )
    asset_key = models.CharField(
        max_length=200,
        validators=[validate_hotel_image_asset_key],
    )
    alt_text = models.CharField(max_length=200)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("sort_order", "id")

    def clean(self) -> None:
        super().clean()
        if (
            self.room_type_id
            and self.hotel_id
            and self.room_type.hotel_id != self.hotel_id
        ):
            raise ValidationError(
                {"room_type": "Jenis kamar harus dimiliki oleh hotel yang sama."}
            )
