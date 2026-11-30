from django.urls import path

from apps.analytics import api

app_name = "analytics_api"

urlpatterns = [
    path("summary/", api.summary, name="summary"),
    path("aspects/", api.aspects, name="aspects"),
    path("trends/", api.trends, name="trends"),
    path("by-rating/", api.by_rating, name="by_rating"),
]
