from django.urls import path

from apps.reviews.api import review_collection

urlpatterns = [
    path("", review_collection, name="reviews"),
]
