from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from apps.hotels.assets import HOTEL_IMAGE_ASSET_SOURCES
from apps.hotels.forms import (
    FACILITY_ICON_CHOICES,
    FacilityForm,
    HotelImageForm,
    HotelProfileForm,
    RoomTypeForm,
    asset_gallery_items,
)
from apps.hotels.models import (
    Facility,
    Hotel,
    HotelImage,
    RoomType,
    validate_amenities,
)
from apps.analytics.services import get_analytics_data
from apps.hotels.presentation import (
    DEFAULT_DISPLAY_ADDRESS,
    DEFAULT_DISPLAY_DESCRIPTION,
    DEFAULT_DISPLAY_EMAIL,
    DEFAULT_DISPLAY_NAME,
    DEFAULT_DISPLAY_PHONE,
    DEFAULT_DISPLAY_TAGLINE,
    fill_blank_contact_defaults,
    hotel_map_links,
    is_placeholder_hotel,
    public_hotel_copy,
    sanitize_placeholder_hotel,
)
from apps.reviews.models import Review


def _is_staff(user) -> bool:
    return bool(user and user.is_authenticated and user.is_staff)


def _hotel_context() -> dict:
    hotel = Hotel.objects.filter(singleton_key=1).first()
    facilities: list[Facility] = []
    room_types: list[RoomType] = []
    images: list[HotelImage] = []
    if hotel is not None:
        fill_blank_contact_defaults(hotel)
        hotel.refresh_from_db()
        facilities = list(
            Facility.objects.filter(hotel=hotel, active=True).order_by(
                "sort_order", "name"
            )
        )
        room_types = list(
            RoomType.objects.filter(hotel=hotel)
            .prefetch_related("images")
            .order_by("sort_order", "name")
        )
        images = list(
            HotelImage.objects.filter(hotel=hotel)
            .select_related("room_type")
            .order_by("sort_order", "id")
        )

    return {
        "hotel": hotel,
        "facilities": facilities,
        "room_types": room_types,
        "images": images,
        "using_demo": is_placeholder_hotel(hotel),
        "demo_banner": False,
        **public_hotel_copy(hotel),
        **hotel_map_links(hotel),
    }


def _public_summary(hotel: Hotel | None) -> dict:
    queryset = Review.objects.filter(hotel=hotel) if hotel else Review.objects.none()
    return get_analytics_data(queryset)["summary"]


def home(request: HttpRequest) -> HttpResponse:
    context = _hotel_context()
    context["page_title"] = "Beranda"
    context["summary"] = _public_summary(context["hotel"])
    # 3 ulasan paling positif untuk section "Cerita dari Tamu Kami" (Beranda)
    hotel_obj = context.get("hotel")
    if hotel_obj:
        context["recent_reviews"] = Review.objects.filter(hotel=hotel_obj).order_by(
            "-rating", "-reviewed_at", "-created_at"
        )[:3]
    else:
        context["recent_reviews"] = Review.objects.none()
    return render(request, "public/home.html", context)


def hotel(request: HttpRequest) -> HttpResponse:
    context = _hotel_context()
    context["page_title"] = "Tentang Hotel"
    context["summary"] = _public_summary(context["hotel"])
    return render(request, "public/hotel.html", context)


def rooms(request: HttpRequest) -> HttpResponse:
    context = _hotel_context()
    context["page_title"] = "Jenis Kamar"
    return render(request, "public/rooms.html", context)


def _ensure_hotel() -> Hotel:
    hotel, created = Hotel.objects.get_or_create(
        singleton_key=1,
        defaults={
            "name": DEFAULT_DISPLAY_NAME,
            "tagline": DEFAULT_DISPLAY_TAGLINE,
            "description": DEFAULT_DISPLAY_DESCRIPTION,
            "address": DEFAULT_DISPLAY_ADDRESS,
            "contact_phone": DEFAULT_DISPLAY_PHONE,
            "contact_email": DEFAULT_DISPLAY_EMAIL,
        },
    )
    if not created:
        sanitize_placeholder_hotel(hotel)
        hotel.refresh_from_db()
        fill_blank_contact_defaults(hotel)
        hotel.refresh_from_db()
    return hotel


def _dashboard_context(
    hotel: Hotel,
    *,
    profile_form: HotelProfileForm | None = None,
    facility_form: FacilityForm | None = None,
    room_form: RoomTypeForm | None = None,
    image_form: HotelImageForm | None = None,
    editing_facility: Facility | None = None,
    editing_room: RoomType | None = None,
) -> dict:
    facilities = list(
        Facility.objects.filter(hotel=hotel).order_by("sort_order", "name")
    )
    room_types = list(
        RoomType.objects.filter(hotel=hotel)
        .prefetch_related("images")
        .order_by("sort_order", "name")
    )
    images = list(
        HotelImage.objects.filter(hotel=hotel)
        .select_related("room_type")
        .order_by("sort_order", "id")
    )
    return {
        "hotel": hotel,
        "facilities": facilities,
        "room_types": room_types,
        "images": images,
        "profile_form": profile_form or HotelProfileForm(instance=hotel),
        "facility_form": facility_form or FacilityForm(instance=editing_facility),
        "room_form": room_form or RoomTypeForm(instance=editing_room),
        "image_form": image_form or HotelImageForm(hotel=hotel),
        "editing_facility": editing_facility,
        "editing_room": editing_room,
        "facility_icon_choices": FACILITY_ICON_CHOICES,
        "asset_gallery_items": asset_gallery_items(),
        "asset_allowlist_count": len(
            [k for k, v in HOTEL_IMAGE_ASSET_SOURCES.items() if v and v.strip()]
        ),
        "demo_banner": False,
        "admin_nav": "hotel",
    }


@login_required(login_url="accounts:login")
@user_passes_test(_is_staff, login_url="accounts:login")
@require_http_methods(["GET", "POST"])
def dashboard_hotel(request: HttpRequest) -> HttpResponse:
    hotel = _ensure_hotel()
    editing_facility: Facility | None = None
    editing_room: RoomType | None = None

    if request.method == "GET":
        facility_id = request.GET.get("edit_facility")
        room_id = request.GET.get("edit_room")
        if facility_id:
            editing_facility = get_object_or_404(Facility, pk=facility_id, hotel=hotel)
        if room_id:
            editing_room = get_object_or_404(RoomType, pk=room_id, hotel=hotel)
        return render(
            request,
            "dashboard/hotel.html",
            _dashboard_context(
                hotel,
                editing_facility=editing_facility,
                editing_room=editing_room,
            ),
        )

    intent = (request.POST.get("intent") or "").strip()

    if intent == "save_profile":
        form = HotelProfileForm(request.POST, instance=hotel)
        if form.is_valid():
            form.save()
            messages.success(
                request, "Profil hotel disimpan. Perubahan tampil di halaman publik."
            )
            return redirect("hotels:dashboard_hotel")
        return render(
            request,
            "dashboard/hotel.html",
            _dashboard_context(hotel, profile_form=form),
        )

    if intent == "save_facility":
        facility_id = request.POST.get("facility_id") or ""
        instance = None
        if facility_id:
            instance = get_object_or_404(Facility, pk=facility_id, hotel=hotel)
        form = FacilityForm(request.POST, instance=instance)
        if form.is_valid():
            facility = form.save(commit=False)
            facility.hotel = hotel
            facility.save()
            messages.success(request, "Fasilitas disimpan.")
            return redirect("hotels:dashboard_hotel")
        return render(
            request,
            "dashboard/hotel.html",
            _dashboard_context(
                hotel,
                facility_form=form,
                editing_facility=instance,
            ),
        )

    if intent == "delete_facility":
        facility = get_object_or_404(
            Facility, pk=request.POST.get("facility_id"), hotel=hotel
        )
        facility.delete()
        messages.success(request, "Fasilitas dihapus.")
        return redirect("hotels:dashboard_hotel")

    if intent == "save_room":
        room_id = request.POST.get("room_id") or ""
        instance = None
        if room_id:
            instance = get_object_or_404(RoomType, pk=room_id, hotel=hotel)
        form = RoomTypeForm(request.POST, instance=instance)
        if form.is_valid():
            room = form.save(commit=False)
            room.hotel = hotel
            try:
                room.full_clean(exclude=("amenities",))
                validate_amenities(room.amenities)
                room.save()
                selected_image_key = (
                    form.cleaned_data.get("image_asset_key") or ""
                ).strip()
                if selected_image_key:
                    existing_img = room.images.order_by("sort_order", "id").first()
                    if existing_img is not None:
                        existing_img.asset_key = selected_image_key
                        if not (existing_img.alt_text or "").strip():
                            existing_img.alt_text = f"Foto {room.name}"
                        existing_img.full_clean()
                        existing_img.save()
                    else:
                        new_img = HotelImage(
                            hotel=hotel,
                            room_type=room,
                            asset_key=selected_image_key,
                            alt_text=f"Foto {room.name}",
                            sort_order=room.sort_order,
                        )
                        new_img.full_clean()
                        new_img.save()
                elif "image_asset_key" in request.POST and instance is not None:
                    # Admin memilih "Gunakan foto bawaan" saat edit kamar.
                    room.images.filter(alt_text__startswith="Foto ").delete()
                    room.images.update(room_type=None)
            except ValidationError as exc:
                if hasattr(exc, "message_dict"):
                    for field, errs in exc.message_dict.items():
                        form.add_error(
                            field if field in form.fields else None,
                            errs,
                        )
                else:
                    form.add_error(None, exc.messages)
                return render(
                    request,
                    "dashboard/hotel.html",
                    _dashboard_context(
                        hotel,
                        room_form=form,
                        editing_room=instance,
                    ),
                )
            messages.success(request, "Jenis kamar disimpan.")
            return redirect("hotels:dashboard_hotel")
        return render(
            request,
            "dashboard/hotel.html",
            _dashboard_context(
                hotel,
                room_form=form,
                editing_room=instance,
            ),
        )

    if intent == "delete_room":
        room = get_object_or_404(RoomType, pk=request.POST.get("room_id"), hotel=hotel)
        room.delete()
        messages.success(request, "Jenis kamar dihapus.")
        return redirect("hotels:dashboard_hotel")

    if intent == "save_image":
        form = HotelImageForm(request.POST, hotel=hotel)
        if form.is_valid():
            image = form.save(commit=False)
            image.hotel = hotel
            image.full_clean()
            image.save()
            messages.success(request, "Gambar galeri ditambahkan.")
            return redirect("hotels:dashboard_hotel")
        return render(
            request,
            "dashboard/hotel.html",
            _dashboard_context(hotel, image_form=form),
        )

    if intent == "delete_image":
        image = get_object_or_404(
            HotelImage, pk=request.POST.get("image_id"), hotel=hotel
        )
        image.delete()
        messages.success(request, "Gambar galeri dihapus.")
        return redirect("hotels:dashboard_hotel")

    messages.error(request, "Aksi tidak dikenali.")
    return redirect("hotels:dashboard_hotel")


@login_required(login_url="accounts:login")
@user_passes_test(_is_staff, login_url="accounts:login")
def manage_hotel(request: HttpRequest) -> HttpResponse:
    """Compat sprint-2 route: arahkan ke dashboard hotel A4."""
    return redirect("hotels:dashboard_hotel")
