"""Form UI hotel (A4 B2.2). Validasi bisnis mengikuti model/allowlist A3."""

from __future__ import annotations

from django import forms

from apps.hotels.assets import HOTEL_IMAGE_ASSET_SOURCES
from apps.hotels.models import Facility, Hotel, HotelImage, RoomType

FACILITY_ICON_CHOICES: list[tuple[str, str]] = [
    ("wifi", "Wi-Fi"),
    ("pool", "Kolam Renang"),
    ("restaurant", "Restoran & Bar"),
    ("parking", "Area Parkir"),
    ("ac", "AC Sentral"),
    ("reception", "Resepsionis 24 Jam"),
    ("gym", "Pusat Kebugaran"),
    ("spa", "Spa & Wellness"),
    ("breakfast", "Sarapan"),
    ("lounge", "Lounge & Kafe"),
    ("shuttle", "Antar-Jemput"),
    ("laundry", "Laundry"),
]

ASSET_FRIENDLY_LABELS: dict[str, str] = {
    "images/hotel/hero/lobby-evening.jpg": "Lobi Malam (Hero)",
    "images/hotel/about/lobby.jpg": "Lobi Utama",
    "images/hotel/about/pool.jpg": "Kolam Renang",
    "images/hotel/about/restaurant.jpg": "Restoran",
    "images/hotel/rooms/standard.jpg": "Kamar Standard",
    "images/hotel/rooms/deluxe.jpg": "Kamar Deluxe",
    "images/hotel/rooms/suite.jpg": "Kamar Suite",
    "images/hotel/gallery/exterior-night.jpg": "Eksterior Malam",
    "images/hotel/gallery/resort-pool.jpg": "Area Resort & Kolam",
}


def friendly_asset_label(key: str) -> str:
    if key in ASSET_FRIENDLY_LABELS:
        return ASSET_FRIENDLY_LABELS[key]
    filename = key.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    return filename.replace("-", " ").replace("_", " ").title()


class HotelProfileForm(forms.ModelForm):
    class Meta:
        model = Hotel
        fields = (
            "name",
            "tagline",
            "description",
            "address",
            "contact_email",
            "contact_phone",
            "star_level",
            "established_year",
            "total_rooms",
        )
        labels = {
            "name": "Nama hotel",
            "tagline": "Tagline",
            "description": "Deskripsi",
            "address": "Alamat lengkap",
            "contact_email": "Email kontak",
            "contact_phone": "Telepon kontak",
            "star_level": "Bintang hotel (1–5)",
            "established_year": "Tahun berdiri",
            "total_rooms": "Jumlah kamar",
        }
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "autocomplete": "organization",
                    "placeholder": "cth. HOTELINS Bali",
                }
            ),
            "tagline": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "cth. Destinasi Menginap Premium",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Jelaskan profil singkat dan keunggulan hotel...",
                }
            ),
            "address": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 2,
                    "placeholder": "Jalan, kecamatan, kota, kode pos...",
                }
            ),
            "contact_email": forms.EmailInput(
                attrs={"class": "form-control", "placeholder": "info@hotelins.test"}
            ),
            "contact_phone": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "+62 361 234 5678"}
            ),
            "star_level": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 1,
                    "max": 5,
                    "placeholder": "1–5",
                }
            ),
            "established_year": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 1800,
                    "max": 2100,
                    "placeholder": "cth. 2019",
                }
            ),
            "total_rooms": forms.NumberInput(
                attrs={"class": "form-control", "min": 0, "placeholder": "cth. 48"}
            ),
        }

    def clean_star_level(self) -> int | None:
        """Validasi star_level 1–5 di form layer (sumber: RULES §5 schema Hotel)."""
        value = self.cleaned_data.get("star_level")
        if value is not None and not (1 <= value <= 5):
            raise forms.ValidationError(
                "Bintang hotel harus antara 1 dan 5.",
                code="star_level_out_of_range",
            )
        return value


class FacilityForm(forms.ModelForm):
    class Meta:
        model = Facility
        fields = ("name", "description", "icon_key", "active", "sort_order")
        labels = {
            "name": "Nama fasilitas",
            "description": "Deskripsi",
            "icon_key": "Ikon fasilitas",
            "active": "Aktif di halaman publik",
            "sort_order": "Urutan tampil",
        }
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "cth. Kolam Renang, Wi-Fi Gratis",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 2,
                    "placeholder": "Jelaskan layanan atau jam operasional fasilitas...",
                }
            ),
            "active": forms.CheckboxInput(
                attrs={"class": "form-check-input", "role": "switch"}
            ),
            "sort_order": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices: list[tuple[str, str]] = [
            ("", "— Tanpa ikon —"),
            *FACILITY_ICON_CHOICES,
        ]
        current_key = (
            (self.instance.icon_key or "").strip()
            if self.instance and self.instance.pk
            else ""
        )
        known_keys = {k for k, _ in choices}
        if current_key and current_key not in known_keys:
            choices.append((current_key, current_key))
        self.fields["icon_key"] = forms.ChoiceField(
            required=False,
            choices=choices,
            label="Ikon fasilitas",
            widget=forms.Select(attrs={"class": "form-select"}),
        )


def asset_key_choices() -> list[tuple[str, str]]:
    return [
        (key, friendly_asset_label(key))
        for key, source in sorted(HOTEL_IMAGE_ASSET_SOURCES.items())
        if source and source.strip()
    ]


def asset_gallery_items() -> list[dict[str, str]]:
    return [
        {"key": key, "label": friendly_asset_label(key)}
        for key, source in sorted(HOTEL_IMAGE_ASSET_SOURCES.items())
        if source and source.strip()
    ]


class RoomTypeForm(forms.ModelForm):
    image_asset_key = forms.ChoiceField(
        required=False,
        label="Foto kamar (opsional)",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    amenities_text = forms.CharField(
        required=False,
        label="Fasilitas kamar",
        help_text='Tulis satu fasilitas per baris (mis. Wi-Fi Gratis, Smart TV 42").',
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Wi-Fi Gratis\nAC Individual\nSmart TV",
            }
        ),
    )

    class Meta:
        model = RoomType
        fields = (
            "name",
            "description",
            "capacity",
            "area_m2",
            "bed_info",
            "floor_info",
            "sort_order",
        )
        labels = {
            "name": "Nama jenis kamar",
            "description": "Deskripsi",
            "capacity": "Kapasitas tamu",
            "area_m2": "Luas (m²)",
            "bed_info": "Informasi tempat tidur",
            "floor_info": "Informasi lantai",
            "sort_order": "Urutan tampil",
        }
        widgets = {
            "name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "cth. Deluxe Room"}
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 2,
                    "placeholder": "Jelaskan keunggulan dan suasana kamar...",
                }
            ),
            "capacity": forms.NumberInput(
                attrs={"class": "form-control", "min": 1, "placeholder": "2"}
            ),
            "area_m2": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 0.01,
                    "step": "0.01",
                    "placeholder": "32.5",
                }
            ),
            "bed_info": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "cth. 1 King Bed / 2 Twin",
                }
            ),
            "floor_info": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "cth. Lantai 3–8"}
            ),
            "sort_order": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices = asset_key_choices()
        self.fields["image_asset_key"].choices = [
            ("", "— Gunakan foto bawaan —"),
            *choices,
        ]
        if not choices:
            self.fields["image_asset_key"].disabled = True
        if self.instance and self.instance.pk and not self.is_bound:
            amenities = self.instance.amenities or []
            self.fields["amenities_text"].initial = "\n".join(amenities)
            existing_img = self.instance.images.order_by("sort_order", "id").first()
            if existing_img is not None:
                self.fields["image_asset_key"].initial = existing_img.asset_key

    def clean_amenities_text(self) -> list[str]:
        raw = self.cleaned_data.get("amenities_text") or ""
        items = [line.strip() for line in raw.splitlines() if line.strip()]
        return items

    def save(self, commit: bool = True) -> RoomType:
        instance = super().save(commit=False)
        instance.amenities = self.cleaned_data.get("amenities_text") or []
        if commit:
            instance.save()
        return instance


class HotelImageForm(forms.ModelForm):
    class Meta:
        model = HotelImage
        fields = ("asset_key", "alt_text", "room_type", "sort_order")
        labels = {
            "asset_key": "Pilih foto galeri",
            "alt_text": "Keterangan foto (alt text)",
            "room_type": "Tautkan ke jenis kamar (opsional)",
            "sort_order": "Urutan tampil",
        }
        widgets = {
            "alt_text": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "cth. Area lobi utama dengan pencahayaan hangat",
                }
            ),
            "room_type": forms.Select(attrs={"class": "form-select"}),
            "sort_order": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
        }

    def __init__(self, *args, hotel: Hotel | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        choices = asset_key_choices()
        self.fields["asset_key"] = forms.ChoiceField(
            choices=[("", "— Pilih foto terverifikasi —"), *choices],
            label="Pilih foto galeri",
            widget=forms.Select(attrs={"class": "form-select"}),
        )
        if not choices:
            self.fields["asset_key"].disabled = True
            self.fields[
                "asset_key"
            ].help_text = "Allowlist foto kosong. Tambah aset di static/images/hotel/ terlebih dahulu."
        if hotel is not None:
            self.fields["room_type"].queryset = RoomType.objects.filter(
                hotel=hotel
            ).order_by("sort_order", "name")
            self.fields["room_type"].required = False
        else:
            self.fields["room_type"].queryset = RoomType.objects.none()
