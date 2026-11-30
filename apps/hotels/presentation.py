"""Salinan tampilan publik hotel (A4) — menyembunyikan label placeholder seed."""

from apps.hotels.models import Hotel


def is_placeholder_hotel(hotel: Hotel | None) -> bool:
    if hotel is None:
        return True
    blob = " ".join(
        [
            hotel.name or "",
            hotel.tagline or "",
            hotel.description or "",
        ]
    ).upper()
    return "DEMO" in blob


def public_hotel_copy(hotel: Hotel | None) -> dict[str, str]:
    """Tampilkan hanya profil yang telah diisi, dengan pesan kosong yang jelas."""
    if hotel is None:
        return {
            "display_name": "HOTELINS",
            "display_tagline": "Informasi hotel belum tersedia.",
            "display_description": "Profil hotel belum dikonfigurasi.",
        }

    placeholder = is_placeholder_hotel(hotel)
    return {
        "display_name": "HOTELINS" if placeholder else hotel.name,
        "display_tagline": (
            "Informasi hotel sedang diperbarui."
            if placeholder or not (hotel.tagline or "").strip()
            else hotel.tagline
        ),
        "display_description": (
            "Profil hotel sedang diperbarui."
            if placeholder or not (hotel.description or "").strip()
            else hotel.description
        ),
    }
