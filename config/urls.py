from django.urls import include, path

app_name = "hotelins"

urlpatterns = [
    path(
        "",
        include(("apps.hotels.urls", "hotels"), namespace="hotels"),
    ),
    path(
        "reviews/",
        include(("apps.reviews.urls", "reviews"), namespace="reviews"),
    ),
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
    path(
        "api/v1/admin/analytics/",
        include(
            ("apps.analytics.api_urls", "analytics_api"),
            namespace="analytics_api",
        ),
    ),
    path(
        "api/v1/admin/",
        include(
            ("apps.reviews.admin_api_urls", "reviews_admin_api"),
            namespace="reviews_admin_api",
        ),
    ),
]
