import io
import json
import uuid

from django.http import HttpRequest, HttpResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_protect

from apps.analysis.jobs import retry_failed_job
from apps.analysis.models import AnalysisJob
from apps.hotels.models import Hotel
from apps.reviews.api import _error, _json_body
from apps.reviews.exports import export_review_data, write_csv
from apps.reviews.filters import ReviewFilterError, filter_public_reviews
from apps.reviews.imports import (
    ImportBatchNotFound,
    ImportRequestError,
    commit_import_batch,
    create_import_preview,
    import_batch_data,
    purge_expired_import_previews,
)
from apps.reviews.models import ImportBatch, Review
from apps.reviews.presentation import admin_review_data
from apps.reviews.services import (
    ReviewVersionConflict,
    create_review,
    delete_review,
    update_review,
)
from apps.reviews.validation import ReviewValidationError
from ml.schema import SCHEMA_VERSION


def _success(data: object, *, status: int = 200, meta: dict[str, object] | None = None):
    response_meta = {"schema_version": SCHEMA_VERSION}
    if meta:
        response_meta.update(meta)
    return JsonResponse({"data": data, "meta": response_meta}, status=status)


def _require_admin(request: HttpRequest) -> JsonResponse | None:
    user = request.user
    if not user.is_authenticated:
        return _error("authentication_required", "Login diperlukan.", status=401)
    if not user.is_active or not user.is_staff:
        return _error("permission_denied", "Akses admin diperlukan.", status=403)
    return None


def _review_queryset():
    return (
        Review.objects.select_related(
            "analysis_job",
            "analysis_result",
            "import_batch",
        )
        .prefetch_related("analysis_result__aspects")
        .order_by("-created_at", "id")
    )


def _parse_admin_payload(request: HttpRequest) -> dict[str, object]:
    payload = _json_body(request)
    if not isinstance(payload, dict):
        raise ReviewValidationError(
            {"non_field_errors": ["Masukan harus berupa objek JSON."]}
        )
    return payload


def _validation_response(exc: ReviewValidationError) -> JsonResponse:
    return _error(
        "validation_error",
        "Masukan tidak valid.",
        status=400,
        fields=exc.fields,
    )


@csrf_protect
def admin_review_collection(request: HttpRequest) -> JsonResponse:
    denied = _require_admin(request)
    if denied is not None:
        return denied
    if request.method == "GET":
        try:
            queryset, page, page_size = filter_public_reviews(
                _review_queryset(), request.GET
            )
        except ReviewFilterError as exc:
            return _error(
                "validation_error",
                "Filter tidak valid.",
                status=400,
                fields=exc.fields,
            )
        total = queryset.count()
        offset = (page - 1) * page_size
        data = [
            admin_review_data(review)
            for review in queryset[offset : offset + page_size]
        ]
        return _success(
            data,
            meta={"page": page, "page_size": page_size, "total": total},
        )
    if request.method == "POST":
        try:
            payload = _parse_admin_payload(request)
            result = create_review(
                payload,
                source_type=Review.SourceType.ADMIN,
                imported_by=request.user,
            )
        except ReviewValidationError as exc:
            return _validation_response(exc)
        except Hotel.DoesNotExist:
            return _error(
                "hotel_unavailable",
                "Data hotel belum tersedia.",
                status=503,
            )
        return _success(admin_review_data(result.review), status=201)
    response = _error(
        "method_not_allowed",
        "Metode request tidak didukung.",
        status=405,
    )
    response["Allow"] = "GET, POST"
    return response


@csrf_protect
def admin_review_detail(request: HttpRequest, review_id: uuid.UUID) -> HttpResponse:
    denied = _require_admin(request)
    if denied is not None:
        return denied
    if request.method == "GET":
        review = _review_queryset().filter(pk=review_id).first()
        if review is None:
            return _error("not_found", "Ulasan tidak ditemukan.", status=404)
        return _success(admin_review_data(review))
    if request.method == "PATCH":
        try:
            payload = _parse_admin_payload(request)
        except ReviewValidationError as exc:
            return _validation_response(exc)
        expected_version = payload.get("version")
        if type(expected_version) is not int or expected_version < 1:
            return _error(
                "validation_error",
                "Masukan tidak valid.",
                status=400,
                fields={
                    "version": ["Versi ulasan wajib berupa bilangan bulat positif."]
                },
            )
        allowed_fields = {"rating", "text", "guest_name"}
        if set(payload) - (allowed_fields | {"version"}):
            return _error(
                "validation_error",
                "Masukan tidak valid.",
                status=400,
                fields={
                    "non_field_errors": ["Masukan memuat field yang tidak dikenal."]
                },
            )
        review = Review.objects.filter(pk=review_id).first()
        if review is None:
            return _error("not_found", "Ulasan tidak ditemukan.", status=404)
        merged_payload = {
            "rating": payload.get("rating", review.rating),
            "text": payload.get("text", review.review_text),
            "guest_name": payload.get("guest_name", review.guest_name),
        }
        try:
            update_review(
                review_id,
                merged_payload,
                expected_version=expected_version,
            )
        except ReviewVersionConflict:
            return _error(
                "version_conflict",
                "Ulasan telah berubah; muat ulang sebelum menyimpan.",
                status=409,
            )
        except Review.DoesNotExist:
            return _error("not_found", "Ulasan tidak ditemukan.", status=404)
        except ReviewValidationError as exc:
            return _validation_response(exc)
        updated = _review_queryset().filter(pk=review_id).first()
        return _success(admin_review_data(updated))
    if request.method == "DELETE":
        try:
            delete_review(review_id)
        except Review.DoesNotExist:
            return _error("not_found", "Ulasan tidak ditemukan.", status=404)
        return HttpResponse(status=204)
    response = _error(
        "method_not_allowed",
        "Metode request tidak didukung.",
        status=405,
    )
    response["Allow"] = "GET, PATCH, DELETE"
    return response


@csrf_protect
def retry_review_analysis(request: HttpRequest, review_id: uuid.UUID) -> JsonResponse:
    denied = _require_admin(request)
    if denied is not None:
        return denied
    if request.method != "POST":
        response = _error(
            "method_not_allowed",
            "Metode request tidak didukung.",
            status=405,
        )
        response["Allow"] = "POST"
        return response
    review = Review.objects.filter(pk=review_id).first()
    if review is None:
        return _error("not_found", "Ulasan tidak ditemukan.", status=404)
    job = AnalysisJob.objects.filter(review=review).first()
    if job is None:
        return _error("job_not_found", "Job analisis tidak ditemukan.", status=404)
    if not retry_failed_job(job.pk):
        return _error(
            "retry_not_available",
            "Retry hanya tersedia untuk job berstatus failed.",
            status=409,
        )
    updated = _review_queryset().filter(pk=review_id).first()
    return _success(admin_review_data(updated), status=202)


def _mapping_from_request(request: HttpRequest) -> object:
    raw_mapping = request.POST.get("mapping", "")
    try:
        return json.loads(raw_mapping)
    except json.JSONDecodeError:
        raise ImportRequestError(
            "invalid_mapping",
            "Mapping harus berupa JSON yang valid.",
            field="mapping",
        ) from None


def _import_error_response(exc: ImportRequestError) -> JsonResponse:
    return _error(
        exc.code,
        exc.message,
        status=exc.status,
        fields={exc.field: [exc.message]},
    )


@csrf_protect
def admin_import_preview(request: HttpRequest) -> JsonResponse:
    denied = _require_admin(request)
    if denied is not None:
        return denied
    if request.method != "POST":
        response = _error(
            "method_not_allowed",
            "Metode request tidak didukung.",
            status=405,
        )
        response["Allow"] = "POST"
        return response
    upload = request.FILES.get("file")
    if upload is None:
        return _error(
            "validation_error",
            "File wajib diunggah.",
            status=400,
            fields={"file": ["File wajib diunggah."]},
        )
    try:
        batch, ignored_label_columns = create_import_preview(
            uploader=request.user,
            upload=upload,
            mapping=_mapping_from_request(request),
        )
    except ImportRequestError as exc:
        return _import_error_response(exc)
    data = import_batch_data(
        batch,
        include_token=batch.state == ImportBatch.State.PREVIEW,
    )
    data["ignored_label_columns"] = ignored_label_columns
    return _success(data)


@csrf_protect
def admin_import_commit(request: HttpRequest, batch_id: uuid.UUID) -> JsonResponse:
    denied = _require_admin(request)
    if denied is not None:
        return denied
    if request.method != "POST":
        response = _error(
            "method_not_allowed",
            "Metode request tidak didukung.",
            status=405,
        )
        response["Allow"] = "POST"
        return response
    try:
        payload = _parse_admin_payload(request)
    except ReviewValidationError as exc:
        return _validation_response(exc)
    required_fields = {"commit_token", "mapping", "hotel_id"}
    missing_fields = required_fields - set(payload)
    if missing_fields:
        return _error(
            "validation_error",
            "Masukan tidak lengkap.",
            status=400,
            fields={field: ["Field wajib diisi."] for field in sorted(missing_fields)},
        )
    try:
        commit_token = uuid.UUID(str(payload.get("commit_token", "")))
    except (TypeError, ValueError):
        return _error(
            "validation_error",
            "Masukan tidak valid.",
            status=400,
            fields={"commit_token": ["Token commit wajib berupa UUID."]},
        )
    try:
        batch, replayed = commit_import_batch(
            batch_id=batch_id,
            uploader=request.user,
            commit_token=commit_token,
            mapping=payload.get("mapping"),
            hotel_id=str(payload.get("hotel_id", "")),
        )
    except ImportBatchNotFound:
        return _error("not_found", "Batch impor tidak ditemukan.", status=404)
    except ImportRequestError as exc:
        return _import_error_response(exc)
    return _success(
        import_batch_data(batch),
        status=200 if replayed else 201,
    )


@csrf_protect
def admin_import_detail(request: HttpRequest, batch_id: uuid.UUID) -> JsonResponse:
    denied = _require_admin(request)
    if denied is not None:
        return denied
    if request.method != "GET":
        response = _error(
            "method_not_allowed",
            "Metode request tidak didukung.",
            status=405,
        )
        response["Allow"] = "GET"
        return response
    batch = ImportBatch.objects.filter(pk=batch_id, uploader=request.user).first()
    if batch is None:
        return _error("not_found", "Batch impor tidak ditemukan.", status=404)
    if batch.state == ImportBatch.State.PREVIEW and batch.expires_at <= timezone.now():
        purge_expired_import_previews()
        batch.refresh_from_db()
    return _success(
        import_batch_data(batch, include_token=batch.state == ImportBatch.State.PREVIEW)
    )


@csrf_protect
def admin_review_export(request: HttpRequest) -> HttpResponse:
    denied = _require_admin(request)
    if denied is not None:
        return denied
    if request.method != "GET":
        response = _error(
            "method_not_allowed",
            "Metode request tidak didukung.",
            status=405,
        )
        response["Allow"] = "GET"
        return response
    formats = request.GET.getlist("format")
    if len(formats) > 1:
        return _error(
            "validation_error",
            "Format ekspor hanya boleh diberikan satu kali.",
            status=400,
            fields={"format": ["Format ekspor hanya boleh diberikan satu kali."]},
        )
    export_format = formats[0] if formats else "csv"
    if export_format not in {"csv", "json"}:
        return _error(
            "validation_error",
            "Gunakan format csv atau json.",
            status=400,
            fields={"format": ["Gunakan format csv atau json."]},
        )
    filters = request.GET.copy()
    filters.pop("format", None)
    try:
        queryset, _, _ = filter_public_reviews(_review_queryset(), filters)
    except ReviewFilterError as exc:
        return _error(
            "validation_error",
            "Filter tidak valid.",
            status=400,
            fields=exc.fields,
        )
    rows = export_review_data(queryset)
    if export_format == "json":
        response = JsonResponse(
            {"data": rows, "meta": {"schema_version": SCHEMA_VERSION}},
            json_dumps_params={"ensure_ascii": False},
        )
        response["Content-Disposition"] = 'attachment; filename="hotelins-reviews.json"'
        return response
    output = io.StringIO(newline="")
    write_csv(rows, output)
    response = HttpResponse(output.getvalue(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="hotelins-reviews.csv"'
    return response
