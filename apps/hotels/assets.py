"""Reviewed static image assets allowed for hotel galleries."""

from django.core.exceptions import ValidationError

# Add keys only for reviewed files under static/images/ with recorded provenance.
HOTEL_IMAGE_ASSET_SOURCES: dict[str, str] = {}


def validate_hotel_image_asset_key(value: str) -> None:
    source = HOTEL_IMAGE_ASSET_SOURCES.get(value)
    if source is None or not source.strip():
        raise ValidationError(
            "Asset gambar hotel tidak terdaftar.",
            code="invalid_asset_key",
        )
