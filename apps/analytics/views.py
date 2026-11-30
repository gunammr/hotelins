from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render


def _is_staff(user) -> bool:
    return bool(user and user.is_authenticated and user.is_staff)


@login_required(login_url="accounts:login")
@user_passes_test(_is_staff, login_url="accounts:login")
def dashboard_home(request):
    return render(
        request,
        "dashboard/analytics/home.html",
        {
            "demo_banner": False,
            "admin_nav": "dashboard",
        },
    )
