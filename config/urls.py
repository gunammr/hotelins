from django.urls import include, path

app_name = "hotelins"

urlpatterns = [
    path(
        "accounts/",
        include(("apps.accounts.urls", "accounts"), namespace="accounts"),
    ),
    path(
        "dashboard/",
        include(("apps.analytics.urls", "analytics"), namespace="analytics"),
    ),
    path(
        "health/",
        include(("config.health_urls", "health"), namespace="health"),
    ),
    path(
        "api/v1/reviews/",
        include(("apps.reviews.api_urls", "reviews_api"), namespace="reviews_api"),
    ),
]
