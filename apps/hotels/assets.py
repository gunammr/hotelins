"""Reviewed static image assets allowed for hotel galleries."""

from django.core.exceptions import ValidationError

# Keys = path relatif di bawah static/. Hanya file berprovenance.
# Provenance: static/images/hotel/PROVENANCE.md (Unsplash License, diunduh lokal).
HOTEL_IMAGE_ASSET_SOURCES: dict[str, str] = {
    "images/hotel/hero/lobby-evening.jpg": (
        "Unsplash photo-1742844552700-3926862c5311; lokal 2026-11-30; "
        "https://unsplash.com/license"
    ),
    "images/hotel/about/lobby.jpg": (
        "Unsplash photo-1646991761123-d83ce47c30c9; lokal 2026-11-30; "
        "https://unsplash.com/license"
    ),
    "images/hotel/about/pool.jpg": (
        "Unsplash photo-1582719508461-905c673771fd; lokal 2026-11-30; "
        "https://unsplash.com/license"
    ),
    "images/hotel/about/restaurant.jpg": (
        "Unsplash photo-1643101570532-88c8ecc07c1f; lokal 2026-11-30; "
        "https://unsplash.com/license"
    ),
    "images/hotel/rooms/standard.jpg": (
        "Unsplash photo-1618773928121-c32242e63f39; lokal 2026-11-30; "
        "https://unsplash.com/license"
    ),
    "images/hotel/rooms/deluxe.jpg": (
        "Unsplash photo-1631049307264-da0ec9d70304; lokal 2026-11-30; "
        "https://unsplash.com/license"
    ),
    "images/hotel/rooms/suite.jpg": (
        "Unsplash photo-1711059985570-4c32ed12a12c; lokal 2026-11-30; "
        "https://unsplash.com/license"
    ),
    "images/hotel/gallery/exterior-night.jpg": (
        "Unsplash photo-1571440727633-ca6b05da2008; lokal 2026-11-30; "
        "https://unsplash.com/license"
    ),
    "images/hotel/gallery/resort-pool.jpg": (
        "Unsplash photo-1566073771259-6a8506099945; lokal 2026-11-30; "
        "https://unsplash.com/license"
    ),
}


def validate_hotel_image_asset_key(value: str) -> None:
    source = HOTEL_IMAGE_ASSET_SOURCES.get(value)
    if source is None or not source.strip():
        raise ValidationError(
            "Asset gambar hotel tidak terdaftar.",
            code="invalid_asset_key",
        )
