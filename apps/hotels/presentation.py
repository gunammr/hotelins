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
    """Teks tampilan publik tanpa judul/label DEMO dari seed placeholder."""
    if hotel is None:
        return {
            "display_name": "HOTELINS",
            "display_tagline": (
                "Pengalaman menginap berkelas dengan analisis ulasan tamu "
                "berbasis aspek untuk pelayanan yang terus berkembang."
            ),
            "display_description": (
                "HOTELINS menghadirkan kenyamanan kamar, keramahtamahan staf, "
                "serta pengelolaan masukan tamu yang terstruktur berdasarkan "
                "aspek layanan."
            ),
        }

    placeholder = is_placeholder_hotel(hotel)
    return {
        "display_name": "HOTELINS" if placeholder else hotel.name,
        "display_tagline": (
            "Pengalaman menginap yang nyaman dan berkesan."
            if placeholder or not (hotel.tagline or "").strip()
            else hotel.tagline
        ),
        "display_description": (
            "HOTELINS memadukan kenyamanan kamar modern dengan keramahan "
            "layanan untuk pengalaman menginap yang berkesan."
            if placeholder or not (hotel.description or "").strip()
            else hotel.description
        ),
    }
