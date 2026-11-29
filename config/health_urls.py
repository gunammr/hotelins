from django.urls import path

from config.health_views import live, ready

app_name = "health"

urlpatterns = [
    path("live/", live, name="live"),
    path("ready/", ready, name="ready"),
]
