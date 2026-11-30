"""Form UI hotel (A4 B2.2). Validasi bisnis mengikuti model/allowlist A3."""

from __future__ import annotations

from django import forms

from apps.hotels.assets import HOTEL_IMAGE_ASSET_SOURCES
from apps.hotels.models import Facility, Hotel, HotelImage, RoomType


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
            "address": "Alamat",
            "contact_email": "Email kontak",
            "contact_phone": "Telepon kontak",
            "star_level": "Bintang (1–5)",
            "established_year": "Tahun berdiri",
            "total_rooms": "Jumlah kamar",
        }
        widgets = {
            "name": forms.TextInput(
                attrs={"class": "form-control", "autocomplete": "organization"}
            ),
            "tagline": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "address": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "contact_email": forms.EmailInput(attrs={"class": "form-control"}),
            "contact_phone": forms.TextInput(attrs={"class": "form-control"}),
            "star_level": forms.NumberInput(
                attrs={"class": "form-control", "min": 1, "max": 5}
            ),
            "established_year": forms.NumberInput(
                attrs={"class": "form-control", "min": 1800, "max": 2100}
            ),
            "total_rooms": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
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
            "icon_key": "Kunci ikon (opsional)",
            "active": "Aktif di halaman publik",
            "sort_order": "Urutan",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "icon_key": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "contoh: wifi",
                    "autocomplete": "off",
                }
            ),
            "active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "sort_order": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
        }


class RoomTypeForm(forms.ModelForm):
    amenities_text = forms.CharField(
        required=False,
        label="Fasilitas kamar",
        help_text="Satu fasilitas per baris.",
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 3}),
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
            "sort_order": "Urutan",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "capacity": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "area_m2": forms.NumberInput(
                attrs={"class": "form-control", "min": 0.01, "step": "0.01"}
            ),
            "bed_info": forms.TextInput(attrs={"class": "form-control"}),
            "floor_info": forms.TextInput(attrs={"class": "form-control"}),
            "sort_order": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and not self.is_bound:
            amenities = self.instance.amenities or []
            self.fields["amenities_text"].initial = "\n".join(amenities)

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


def asset_key_choices() -> list[tuple[str, str]]:
    return [
        (key, f"{key} — {source}")
        for key, source in sorted(HOTEL_IMAGE_ASSET_SOURCES.items())
        if source and source.strip()
    ]


class HotelImageForm(forms.ModelForm):
    class Meta:
        model = HotelImage
        fields = ("asset_key", "alt_text", "room_type", "sort_order")
        labels = {
            "asset_key": "Asset key (allowlist)",
            "alt_text": "Teks alternatif",
            "room_type": "Jenis kamar (opsional)",
            "sort_order": "Urutan",
        }
        widgets = {
            "alt_text": forms.TextInput(attrs={"class": "form-control"}),
            "room_type": forms.Select(attrs={"class": "form-select"}),
            "sort_order": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
        }

    def __init__(self, *args, hotel: Hotel | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        choices = asset_key_choices()
        self.fields["asset_key"] = forms.ChoiceField(
            choices=[("", "— pilih aset terverifikasi —"), *choices],
            label="Asset key (allowlist)",
            widget=forms.Select(attrs={"class": "form-select"}),
        )
        if not choices:
            self.fields["asset_key"].disabled = True
            self.fields["asset_key"].help_text = (
                "Allowlist kosong. Tambah aset berprovenance di "
                "apps/hotels/assets.py setelah file ada di static/images/."
            )
        if hotel is not None:
            self.fields["room_type"].queryset = RoomType.objects.filter(
                hotel=hotel
            ).order_by("sort_order", "name")
            self.fields["room_type"].required = False
        else:
            self.fields["room_type"].queryset = RoomType.objects.none()
