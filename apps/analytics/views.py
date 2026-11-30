from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render

from ml.schema import Aspect, Polarity


def _is_staff(user) -> bool:
    return bool(user and user.is_authenticated and user.is_active and user.is_staff)


def _filter_context() -> dict:
    return {
        "aspect_choices": [(aspect.name, aspect.value) for aspect in Aspect],
        "polarity_choices": [(polarity.name, polarity.name) for polarity in Polarity],
    }


@login_required(login_url="accounts:login")
@user_passes_test(_is_staff, login_url="accounts:login")
def dashboard_home(request):
    return render(
        request,
        "dashboard/analytics/home.html",
        {
            "demo_banner": False,
            "admin_nav": "dashboard",
            **_filter_context(),
        },
    )


@login_required(login_url="accounts:login")
@user_passes_test(_is_staff, login_url="accounts:login")
def sentiment_page(request):
    return render(
        request,
        "dashboard/analytics/sentiment.html",
        {
            "page_title": "Analisis Sentimen",
            "page_kind": "sentiment",
            "admin_nav": "sentiment",
            **_filter_context(),
        },
    )


@login_required(login_url="accounts:login")
@user_passes_test(_is_staff, login_url="accounts:login")
def aspects_page(request):
    return render(
        request,
        "dashboard/analytics/aspects.html",
        {
            "page_title": "Analisis Aspek",
            "page_kind": "aspects",
            "admin_nav": "aspects",
            **_filter_context(),
        },
    )


@login_required(login_url="accounts:login")
@user_passes_test(_is_staff, login_url="accounts:login")
def complaints_page(request):
    return render(
        request,
        "dashboard/analytics/complaints.html",
        {
            "page_title": "Indikasi Keluhan",
            "page_kind": "complaints",
            "admin_nav": "complaints",
            **_filter_context(),
        },
    )
