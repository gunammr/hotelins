from django.shortcuts import render

from apps.hotels.models import Facility, Hotel, RoomType
from apps.hotels.presentation import is_placeholder_hotel, public_hotel_copy


def _hotel_context() -> dict:
    hotel = Hotel.objects.filter(singleton_key=1).first()
    facilities: list[Facility] = []
    room_types: list[RoomType] = []
    if hotel is not None:
        facilities = list(
            Facility.objects.filter(hotel=hotel, active=True).order_by(
                "sort_order", "name"
            )
        )
        room_types = list(
            RoomType.objects.filter(hotel=hotel).order_by("sort_order", "name")
        )

    return {
        "hotel": hotel,
        "facilities": facilities,
        "room_types": room_types,
        "using_demo": is_placeholder_hotel(hotel),
        "demo_banner": False,
        **public_hotel_copy(hotel),
    }


def home(request):
    context = _hotel_context()
    context["page_title"] = "Beranda"
    return render(request, "public/home.html", context)


def hotel(request):
    context = _hotel_context()
    context["page_title"] = "Tentang Hotel"
    return render(request, "public/hotel.html", context)


def rooms(request):
    context = _hotel_context()
    context["page_title"] = "Jenis Kamar"
    return render(request, "public/rooms.html", context)
