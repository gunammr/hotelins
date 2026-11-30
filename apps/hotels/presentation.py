"""Salinan tampilan hotel (A4) — menyembunyikan label placeholder seed di UI."""

from __future__ import annotations

from apps.hotels.models import Hotel

DEFAULT_DISPLAY_NAME = "HOTELINS"
DEFAULT_DISPLAY_TAGLINE = "Pengalaman menginap yang nyaman dan berkesan."
DEFAULT_DISPLAY_DESCRIPTION = (
    "HOTELINS memadukan kenyamanan kamar modern dengan keramahan "
    "layanan untuk pengalaman menginap yang berkesan."
)


def _has_demo_label(value: str | None) -> bool:
    return "DEMO" in (value or "").upper()


def is_placeholder_hotel(hotel: Hotel | None) -> bool:
    if hotel is None:
        return True
    return any(
        _has_demo_label(part) for part in (hotel.name, hotel.tagline, hotel.description)
    )


def public_hotel_copy(hotel: Hotel | None) -> dict[str, str]:
    """Teks tampilan tanpa judul/label DEMO dari seed placeholder."""
    if hotel is None:
        return {
            "display_name": DEFAULT_DISPLAY_NAME,
            "display_tagline": DEFAULT_DISPLAY_TAGLINE,
            "display_description": DEFAULT_DISPLAY_DESCRIPTION,
        }

    name = (hotel.name or "").strip()
    tagline = (hotel.tagline or "").strip()
    description = (hotel.description or "").strip()

    return {
        "display_name": (
            DEFAULT_DISPLAY_NAME if (not name or _has_demo_label(name)) else name
        ),
        "display_tagline": (
            DEFAULT_DISPLAY_TAGLINE
            if (not tagline or _has_demo_label(tagline))
            else tagline
        ),
        "display_description": (
            DEFAULT_DISPLAY_DESCRIPTION
            if (not description or _has_demo_label(description))
            else description
        ),
    }


def sanitize_placeholder_hotel(hotel: Hotel) -> Hotel:
    """Tulis ulang field seed berlabel DEMO agar form/admin tidak menampilkan judul DEMO."""
    if not is_placeholder_hotel(hotel):
        return hotel

    copy = public_hotel_copy(hotel)
    hotel.name = copy["display_name"]
    hotel.tagline = copy["display_tagline"]
    hotel.description = copy["display_description"]
    hotel.save(update_fields=["name", "tagline", "description", "updated_at"])
    return hotel
