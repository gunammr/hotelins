from django.urls import path

from apps.hotels import views

app_name = "hotels"

urlpatterns = [
    path("", views.home, name="home"),
    path("hotel/", views.hotel, name="hotel"),
    path("rooms/", views.rooms, name="rooms"),
    path("dashboard/hotel/", views.dashboard_hotel, name="dashboard_hotel"),
]
