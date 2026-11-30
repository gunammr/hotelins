"""Salinan tampilan hotel (A4) — menyembunyikan label placeholder seed di UI."""

from __future__ import annotations

from urllib.parse import quote_plus

from apps.hotels.models import Hotel

DEFAULT_DISPLAY_NAME = "HOTELINS"
DEFAULT_DISPLAY_TAGLINE = "Pengalaman menginap yang nyaman dan berkesan."
DEFAULT_DISPLAY_DESCRIPTION = (
    "HOTELINS memadukan kenyamanan kamar modern dengan keramahan "
    "layanan untuk pengalaman menginap yang berkesan."
)
# Alamat contoh sekitar Denpasar (untuk peta publik bila field masih kosong).
DEFAULT_DISPLAY_ADDRESS = (
    "Jl. Teuku Umar No. 88, Dauh Puri Klod, Denpasar Barat, "
    "Denpasar, Bali 80114"
)
DEFAULT_DISPLAY_PHONE = "+62 361 234 5678"
DEFAULT_DISPLAY_EMAIL = "info@hotelins.test"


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


def fill_blank_contact_defaults(hotel: Hotel) -> Hotel:
    """Isi alamat/kontak kosong dengan contoh Denpasar agar peta publik aktif."""
    updates: list[str] = []
    if not (hotel.address or "").strip():
        hotel.address = DEFAULT_DISPLAY_ADDRESS
        updates.append("address")
    if not (hotel.contact_phone or "").strip():
        hotel.contact_phone = DEFAULT_DISPLAY_PHONE
        updates.append("contact_phone")
    if not (hotel.contact_email or "").strip():
        hotel.contact_email = DEFAULT_DISPLAY_EMAIL
        updates.append("contact_email")
    if updates:
        hotel.save(update_fields=[*updates, "updated_at"])
    return hotel


def hotel_map_links(hotel: Hotel | None) -> dict[str, str]:
    """URL peta dari alamat operasional (tanpa lat/lng terpisah)."""
    address = (hotel.address or "").strip() if hotel is not None else ""
    if not address:
        return {
            "map_query": "",
            "map_embed_url": "",
            "map_external_url": "",
        }

    query = quote_plus(address)
    return {
        "map_query": address,
        "map_embed_url": (
            f"https://maps.google.com/maps?q={query}&z=15&output=embed"
        ),
        "map_external_url": (
            f"https://www.google.com/maps/search/?api=1&query={query}"
        ),
    }
