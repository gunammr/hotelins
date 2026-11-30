from django.urls import path

from apps.analytics import views
from apps.hotels import views as hotel_views
from apps.reviews import views as review_views

app_name = "analytics"

urlpatterns = [
    path("", views.dashboard_home, name="dashboard_home"),
    path("hotel/", hotel_views.manage_hotel, name="manage_hotel"),
    path("sentiment/", views.sentiment_page, name="sentiment"),
    path("aspects/", views.aspects_page, name="aspects"),
    path("complaints/", views.complaints_page, name="complaints"),
    path("reviews/", review_views.admin_review_list, name="admin_review_list"),
    path(
        "reviews/<uuid:review_id>/",
        review_views.admin_review_detail,
        name="admin_review_detail",
    ),
    path("imports/", review_views.admin_imports, name="admin_imports"),
]
