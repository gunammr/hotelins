"""Staff forms for the single HOTELINS property."""

from django import forms
from django.forms import modelformset_factory

from apps.hotels.assets import HOTEL_IMAGE_ASSET_SOURCES
from apps.hotels.models import Facility, Hotel, HotelImage, RoomType


class HotelForm(forms.ModelForm):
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
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "address": forms.Textarea(attrs={"rows": 2}),
        }

    def clean_star_level(self):
        value = self.cleaned_data["star_level"]
        if value is not None and not 1 <= value <= 5:
            raise forms.ValidationError("Bintang harus antara 1 dan 5.")
        return value


class FacilityForm(forms.ModelForm):
    class Meta:
        model = Facility
        fields = ("name", "description", "icon_key", "active", "sort_order")
        widgets = {"description": forms.Textarea(attrs={"rows": 2})}


class RoomTypeForm(forms.ModelForm):
    amenities_text = forms.CharField(
        label="Fasilitas kamar (satu per baris)",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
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
        widgets = {"description": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and not self.is_bound:
            self.initial["amenities_text"] = "\n".join(self.instance.amenities)

    def save(self, commit=True):
        room = super().save(commit=False)
        room.amenities = [
            item.strip()
            for item in self.cleaned_data["amenities_text"].splitlines()
            if item.strip()
        ]
        if commit:
            room.save()
            self.save_m2m()
        return room


class HotelImageForm(forms.ModelForm):
    asset_key = forms.ChoiceField(label="Aset foto")

    class Meta:
        model = HotelImage
        fields = ("asset_key", "alt_text", "room_type", "sort_order")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["asset_key"].choices = [
            (key, key)
            for key, source in sorted(HOTEL_IMAGE_ASSET_SOURCES.items())
            if source.strip()
        ]


FacilityFormSet = modelformset_factory(
    Facility, form=FacilityForm, extra=1, can_delete=True
)
RoomTypeFormSet = modelformset_factory(
    RoomType, form=RoomTypeForm, extra=1, can_delete=True
)
HotelImageFormSet = modelformset_factory(
    HotelImage, form=HotelImageForm, extra=1, can_delete=True
)
