from django.shortcuts import render

from apps.hotels.models import Facility, Hotel, RoomType


def _hotel_context() -> dict:
    hotel = Hotel.objects.filter(singleton_key=1).first()
    if hotel is None:
        return {
            "hotel": None,
            "facilities": [],
            "room_types": [],
            "demo_banner": True,
            "using_demo": True,
        }
    facilities = list(
        Facility.objects.filter(hotel=hotel, active=True).order_by("sort_order", "name")
    )
    room_types = list(RoomType.objects.filter(hotel=hotel).order_by("sort_order", "name"))
    using_demo = "DEMO" in (hotel.name or "").upper()
    return {
        "hotel": hotel,
        "facilities": facilities,
        "room_types": room_types,
        "demo_banner": using_demo,
        "using_demo": using_demo,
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
