from dataclasses import dataclass


@dataclass(frozen=True)
class ReviewInput:
    rating: int
    text: str
    guest_name: str | None


class ReviewValidationError(ValueError):
    def __init__(self, fields: dict[str, list[str]]) -> None:
        super().__init__("Masukan ulasan tidak valid.")
        self.fields = fields


def validate_review_input(payload: object) -> ReviewInput:
    if not isinstance(payload, dict):
        raise ReviewValidationError(
            {"non_field_errors": ["Masukan harus berupa objek JSON."]}
        )

    allowed_fields = {"rating", "text", "guest_name"}
    unknown_fields = set(payload) - allowed_fields
    errors: dict[str, list[str]] = {}
    if unknown_fields:
        errors["non_field_errors"] = ["Masukan memuat field yang tidak dikenal."]

    rating_value = payload.get("rating")
    rating: int | None = None
    if type(rating_value) is not int or not 1 <= rating_value <= 5:
        errors["rating"] = ["Gunakan bilangan bulat 1–5."]
    else:
        rating = rating_value

    text_value = payload.get("text")
    text: str | None = None
    if not isinstance(text_value, str):
        errors["text"] = ["Ulasan wajib berupa teks."]
    else:
        text = text_value.strip()
        if not 10 <= len(text) <= 5000:
            errors["text"] = ["Ulasan harus 10–5.000 karakter setelah trim."]

    guest_name_value = payload.get("guest_name")
    guest_name: str | None = None
    if guest_name_value is not None:
        if not isinstance(guest_name_value, str):
            errors["guest_name"] = ["Nama tamu harus berupa teks."]
        else:
            guest_name = guest_name_value.strip() or None
            if guest_name is not None and len(guest_name) > 100:
                errors["guest_name"] = ["Nama tamu maksimal 100 karakter."]

    if errors:
        raise ReviewValidationError(errors)

    assert rating is not None
    assert text is not None
    return ReviewInput(rating=rating, text=text, guest_name=guest_name)
