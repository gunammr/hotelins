from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction
from django.shortcuts import render
from django.shortcuts import redirect
from django.templatetags.static import static

from apps.analytics.views import _is_staff
from apps.analytics.services import get_analytics_data
from apps.hotels.assets import HOTEL_IMAGE_ASSET_SOURCES
from apps.hotels.forms import (
    FacilityFormSet,
    HotelForm,
    HotelImageFormSet,
    RoomTypeFormSet,
)
from apps.hotels.models import Facility, Hotel, HotelImage, RoomType
from apps.hotels.presentation import is_placeholder_hotel, public_hotel_copy
from apps.reviews.models import Review


def _hotel_context() -> dict:
    hotel = Hotel.objects.filter(singleton_key=1).first()
    facilities: list[Facility] = []
    room_types: list[RoomType] = []
    images: list[dict[str, str]] = []
    if hotel is not None:
        facilities = list(
            Facility.objects.filter(hotel=hotel, active=True).order_by(
                "sort_order", "name"
            )
        )
        room_types = list(
            RoomType.objects.filter(hotel=hotel).order_by("sort_order", "name")
        )
        images = [
            {
                "url": static(f"images/{image.asset_key}"),
                "alt_text": image.alt_text,
            }
            for image in HotelImage.objects.filter(hotel=hotel).order_by(
                "sort_order", "id"
            )
            if HOTEL_IMAGE_ASSET_SOURCES.get(image.asset_key, "").strip()
        ]

    return {
        "hotel": hotel,
        "facilities": facilities,
        "room_types": room_types,
        "images": images,
        "using_demo": is_placeholder_hotel(hotel),
        "demo_banner": is_placeholder_hotel(hotel),
        **public_hotel_copy(hotel),
    }


def _public_summary(hotel: Hotel | None) -> dict:
    queryset = Review.objects.filter(hotel=hotel) if hotel else Review.objects.none()
    return get_analytics_data(queryset)["summary"]


def home(request):
    context = _hotel_context()
    context["page_title"] = "Beranda"
    context["summary"] = _public_summary(context["hotel"])
    return render(request, "public/home.html", context)


def hotel(request):
    context = _hotel_context()
    context["page_title"] = "Tentang Hotel"
    context["summary"] = _public_summary(context["hotel"])
    return render(request, "public/hotel.html", context)


def rooms(request):
    context = _hotel_context()
    context["page_title"] = "Jenis Kamar"
    return render(request, "public/rooms.html", context)


@login_required(login_url="accounts:login")
@user_passes_test(_is_staff, login_url="accounts:login")
def manage_hotel(request):
    hotel = Hotel.objects.filter(singleton_key=1).first()
    if hotel is None:
        return render(request, "dashboard/hotel.html", {"hotel": None}, status=503)

    action = request.POST.get("action") if request.method == "POST" else None
    hotel_form = HotelForm(
        request.POST if action == "profile" else None,
        instance=hotel,
    )
    facility_forms = FacilityFormSet(
        request.POST if action == "facilities" else None,
        queryset=Facility.objects.filter(hotel=hotel),
        prefix="facilities",
    )
    room_forms = RoomTypeFormSet(
        request.POST if action == "rooms" else None,
        queryset=RoomType.objects.filter(hotel=hotel),
        prefix="rooms",
    )
    image_forms = HotelImageFormSet(
        request.POST if action == "images" else None,
        queryset=HotelImage.objects.filter(hotel=hotel),
        prefix="images",
    )
    for form in image_forms.forms:
        form.instance.hotel = hotel
        form.fields["room_type"].queryset = RoomType.objects.filter(hotel=hotel)

    if action == "profile" and hotel_form.is_valid():
        hotel_form.save()
        messages.success(request, "Profil hotel disimpan.")
        return redirect("analytics:manage_hotel")

    if action in {"facilities", "rooms", "images"}:
        formset = {
            "facilities": facility_forms,
            "rooms": room_forms,
            "images": image_forms,
        }[action]
        for form in formset.forms:
            form.instance.hotel = hotel
        if formset.is_valid():
            with transaction.atomic():
                instances = formset.save(commit=False)
                for deleted in formset.deleted_objects:
                    deleted.delete()
                for instance in instances:
                    instance.hotel = hotel
                    instance.save()
            messages.success(request, "Data hotel disimpan.")
            return redirect("analytics:manage_hotel")

    return render(
        request,
        "dashboard/hotel.html",
        {
            "hotel": hotel,
            "hotel_form": hotel_form,
            "facility_forms": facility_forms,
            "room_forms": room_forms,
            "image_forms": image_forms,
            "image_asset_available": any(
                source.strip() for source in HOTEL_IMAGE_ASSET_SOURCES.values()
            ),
        },
    )
