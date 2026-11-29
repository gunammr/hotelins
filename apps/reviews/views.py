from django.contrib import messages
from django.shortcuts import render

from apps.reviews.models import Review


def review_list(request):
    reviews = list(
        Review.objects.select_related("hotel").order_by("-created_at")[:20]
    )
    return render(
        request,
        "public/review_list.html",
        {
            "reviews": reviews,
            "demo_banner": True,
            "page_title": "Ulasan",
        },
    )


def review_create(request):
    if request.method == "POST":
        messages.info(
            request,
            "Scaffold U1: pengiriman ulasan penuh (Idempotency-Key + API) "
            "akan dihubungkan pada penyelesaian U1. Data belum disimpan.",
        )
    return render(
        request,
        "public/review_form.html",
        {
            "demo_banner": True,
            "page_title": "Berikan Ulasan",
        },
    )
