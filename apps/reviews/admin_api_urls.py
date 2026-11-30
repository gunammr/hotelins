from django.urls import path

from apps.reviews.admin_api import (
    admin_import_commit,
    admin_import_detail,
    admin_import_preview,
    admin_review_collection,
    admin_review_detail,
    admin_review_export,
    retry_review_analysis,
)

app_name = "reviews_admin_api"

urlpatterns = [
    path("reviews/", admin_review_collection, name="admin_reviews"),
    path("reviews/export/", admin_review_export, name="admin_review_export"),
    path(
        "reviews/<uuid:review_id>/",
        admin_review_detail,
        name="admin_review_detail",
    ),
    path(
        "reviews/<uuid:review_id>/retry/",
        retry_review_analysis,
        name="admin_review_retry",
    ),
    path("imports/preview/", admin_import_preview, name="admin_import_preview"),
    path(
        "imports/<uuid:batch_id>/commit/",
        admin_import_commit,
        name="admin_import_commit",
    ),
    path("imports/<uuid:batch_id>/", admin_import_detail, name="admin_import_detail"),
]
