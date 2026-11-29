from django.urls import include, path

app_name = "hotelins"

urlpatterns = [
    path(
        "health/",
        include(("config.health_urls", "health"), namespace="health"),
    ),
]
