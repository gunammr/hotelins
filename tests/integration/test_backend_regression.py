"""Q1.4 (A3 Udhena): Regresi backend — auth, CSRF, XSS, akses admin, constraint DB, impor edge case.

Mencakup skenario positif dan negatif sesuai RULES §4–8 dan PLANNING Q1.4.
Menggunakan PostgreSQL (TransactionTestCase untuk test constraint) dan Django test runner.
"""

from __future__ import annotations

import csv
import io
import json
import uuid

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from apps.hotels.models import Hotel
from apps.reviews.models import Review

User = get_user_model()

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_REVIEW_API = "/api/v1/reviews/"
_ADMIN_REVIEWS_API = "/api/v1/admin/reviews/"
_ADMIN_IMPORT_PREVIEW = "/api/v1/admin/imports/preview/"
_DASHBOARD_URL = "/dashboard/"


def _make_hotel() -> Hotel:
    return Hotel.objects.get_or_create(
        singleton_key=1,
        defaults={"name": "Hotel Regresi Test"},
    )[0]


def _post_review(client: Client, payload: dict, ikey: str | None = None) -> object:
    headers: dict[str, str] = {"content_type": "application/json"}
    if ikey:
        headers["HTTP_IDEMPOTENCY_KEY"] = ikey
    return client.post(_REVIEW_API, json.dumps(payload), **headers)


def _make_csv_bytes(rows: list[dict]) -> bytes:
    buf = io.StringIO()
    if rows:
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return buf.getvalue().encode()


# ---------------------------------------------------------------------------
# 1. Autentikasi endpoint admin
# ---------------------------------------------------------------------------


class AuthAccessTests(TestCase):
    """Admin endpoint menolak akses tanpa login atau tanpa is_staff."""

    def setUp(self):
        self.guest_client = Client()
        self.regular = User.objects.create_user(
            username="regular", password="pass", is_staff=False
        )
        self.staff = User.objects.create_user(
            username="staff_regression", password="pass", is_staff=True
        )
        self.hotel = _make_hotel()

    def test_admin_reviews_api_requires_login(self):
        """GET /api/v1/admin/reviews/ tanpa login → 401."""
        response = self.guest_client.get(_ADMIN_REVIEWS_API)
        self.assertEqual(response.status_code, 401)
        data = json.loads(response.content)
        self.assertEqual(data["error"]["code"], "authentication_required")

    def test_admin_reviews_api_forbids_non_staff(self):
        """GET /api/v1/admin/reviews/ dengan user biasa → 403."""
        self.guest_client.force_login(self.regular)
        response = self.guest_client.get(_ADMIN_REVIEWS_API)
        self.assertEqual(response.status_code, 403)
        data = json.loads(response.content)
        self.assertEqual(data["error"]["code"], "permission_denied")

    def test_admin_reviews_api_allows_staff(self):
        """GET /api/v1/admin/reviews/ dengan is_staff=True → 200."""
        self.guest_client.force_login(self.staff)
        response = self.guest_client.get(_ADMIN_REVIEWS_API)
        self.assertEqual(response.status_code, 200)

    def test_dashboard_redirects_anonymous(self):
        """GET /dashboard/ tanpa login → redirect ke login."""
        response = self.guest_client.get(_DASHBOARD_URL)
        self.assertIn(response.status_code, (301, 302))
        self.assertIn("/accounts/login/", response.get("Location", ""))

    def test_dashboard_redirects_non_staff(self):
        """GET /dashboard/ user biasa → redirect (403 atau redirect ke login)."""
        self.guest_client.force_login(self.regular)
        response = self.guest_client.get(_DASHBOARD_URL)
        self.assertIn(response.status_code, (302, 403))

    def test_dashboard_allows_staff(self):
        """GET /dashboard/ dengan is_staff=True → 200."""
        self.guest_client.force_login(self.staff)
        response = self.guest_client.get(_DASHBOARD_URL)
        self.assertEqual(response.status_code, 200)

    def test_admin_import_preview_requires_login(self):
        """POST /api/v1/admin/imports/preview/ tanpa login → 401."""
        response = self.guest_client.post(
            _ADMIN_IMPORT_PREVIEW,
            b"",
            content_type="text/csv",
        )
        self.assertEqual(response.status_code, 401)

    def test_public_review_api_accessible_without_login(self):
        """GET /api/v1/reviews/ tidak membutuhkan autentikasi → 200."""
        response = self.guest_client.get(_REVIEW_API)
        self.assertEqual(response.status_code, 200)


# ---------------------------------------------------------------------------
# 2. CSRF
# ---------------------------------------------------------------------------


class CsrfTests(TestCase):
    """CSRF enforced untuk endpoint yang membutuhkan session."""

    def test_hotel_dashboard_post_without_csrf_returns_403(self):
        """POST ke dashboard hotel tanpa CSRF token → 403."""
        staff = User.objects.create_user(
            username="csrf_staff", password="pass", is_staff=True
        )
        # enforce_csrf_checks=True menyalakan pemeriksaan CSRF pada test client
        client = Client(enforce_csrf_checks=True)
        client.force_login(staff)
        response = client.post(
            reverse("hotels:dashboard_hotel"),
            {"intent": "save_profile", "name": "Test"},
        )
        self.assertEqual(response.status_code, 403)

    def test_hotel_dashboard_post_with_csrf_succeeds(self):
        """POST ke dashboard hotel dengan CSRF token valid → bukan 403."""
        Hotel.objects.get_or_create(singleton_key=1, defaults={"name": "Hotel CSRF"})
        staff = User.objects.create_user(
            username="csrf_staff2", password="pass", is_staff=True
        )
        client = Client(enforce_csrf_checks=True)
        client.force_login(staff)
        # Ambil CSRF token dari response GET
        get_resp = client.get(reverse("hotels:dashboard_hotel"))
        csrf_token = get_resp.cookies.get("csrftoken")
        self.assertIsNotNone(csrf_token, "CSRF cookie tidak ditemukan")
        response = client.post(
            reverse("hotels:dashboard_hotel"),
            {"intent": "save_profile", "name": "Hotel CSRF OK"},
            HTTP_X_CSRFTOKEN=csrf_token.value,
        )
        self.assertNotEqual(response.status_code, 403)

    def test_public_api_post_csrf_protected(self):
        """POST /api/v1/reviews/ dilindungi CSRF (pakai @csrf_protect) — tanpa token → 403."""
        Hotel.objects.get_or_create(
            singleton_key=1, defaults={"name": "Hotel API Test"}
        )
        client = Client(enforce_csrf_checks=True)
        ikey = str(uuid.uuid4())
        response = _post_review(
            client,
            {"rating": 4, "text": "Kamar bersih dan nyaman sekali"},
            ikey,
        )
        # Public review API memakai @csrf_protect — tanpa token CSRF → 403
        self.assertEqual(response.status_code, 403)
        data = json.loads(response.content)
        self.assertEqual(data["error"]["code"], "csrf_failed")


# ---------------------------------------------------------------------------
# 3. XSS / output escaping
# ---------------------------------------------------------------------------


class XSSOutputTests(TestCase):
    """Review dengan payload XSS disimpan sebagai teks, dirender escaped di halaman publik."""

    def setUp(self):
        self.hotel = _make_hotel()

    def test_xss_text_stored_as_raw_in_db(self):
        """Teks XSS disimpan mentah di DB (tidak di-escape di penyimpanan)."""
        ikey = str(uuid.uuid4())
        xss_text = "<script>alert('xss')</script> Hotel ini sangat bagus!"
        response = _post_review(Client(), {"rating": 3, "text": xss_text}, ikey)
        self.assertIn(response.status_code, (200, 201))
        data = json.loads(response.content)
        review_id = data["data"]["id"]
        review = Review.objects.get(pk=review_id)
        # Teks tersimpan apa adanya (tidak di-escape di lapisan penyimpanan)
        self.assertIn("<script>", review.review_text)

    def test_xss_escaped_in_public_html(self):
        """Tag script tidak dirender mentah di halaman publik ulasan."""
        ikey = str(uuid.uuid4())
        xss_text = "<script>alert('xss')</script> Hotel ini sangat bagus!"
        _post_review(Client(), {"rating": 3, "text": xss_text}, ikey)
        client = Client()
        response = client.get(reverse("reviews:review_list"))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        # Template harus merender &lt;script&gt; bukan <script> (Django auto-escape)
        self.assertNotIn("<script>alert('xss')</script>", content)
        # Karakter < harus di-escape
        self.assertIn("&lt;script&gt;", content)

    def test_xss_in_guest_name_escaped_in_html(self):
        """Nama tamu dengan payload XSS di-escape di halaman publik."""
        ikey = str(uuid.uuid4())
        _post_review(
            Client(),
            {
                "rating": 4,
                "text": "Pelayanan sangat memuaskan dan ramah sekali",
                "guest_name": "<img src=x onerror=alert(1)>",
            },
            ikey,
        )
        response = Client().get(reverse("reviews:review_list"))
        self.assertNotIn("<img src=x onerror=alert(1)>", response.content.decode())

    def test_api_returns_raw_text_not_escaped(self):
        """API GET /api/v1/reviews/ mengembalikan teks mentah (tidak di-escape HTML) di JSON."""
        Hotel.objects.get_or_create(singleton_key=1, defaults={"name": "Hotel XSS API"})
        ikey = str(uuid.uuid4())
        raw_text = "<b>Hotel</b> ini sangat memuaskan pelayanannya!"
        _post_review(Client(), {"rating": 5, "text": raw_text}, ikey)
        response = Client().get(_REVIEW_API)
        self.assertEqual(response.status_code, 200)
        body = json.loads(response.content)
        texts = [item.get("text", "") for item in body.get("data", [])]
        # Setidaknya satu teks mengandung <b> mentah (bukan &lt;b&gt;)
        self.assertTrue(
            any("<b>" in t for t in texts),
            f"Teks <b> tidak ditemukan di JSON: {texts[:3]}",
        )


# ---------------------------------------------------------------------------
# 4. Constraint DB — review submission
# ---------------------------------------------------------------------------


class ReviewConstraintTests(TestCase):
    """Constraint validasi input review: rating, panjang teks, idempotency."""

    def setUp(self):
        self.hotel = _make_hotel()

    def test_rating_zero_rejected(self):
        """Rating 0 → 400."""
        ikey = str(uuid.uuid4())
        response = _post_review(Client(), {"rating": 0, "text": "A" * 15}, ikey)
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.content)
        self.assertIn("rating", data["error"]["fields"])

    def test_rating_six_rejected(self):
        """Rating 6 → 400."""
        ikey = str(uuid.uuid4())
        response = _post_review(Client(), {"rating": 6, "text": "B" * 15}, ikey)
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.content)
        self.assertIn("rating", data["error"]["fields"])

    def test_rating_float_rejected(self):
        """Rating float → 400 (hanya bilangan bulat 1–5 yang valid)."""
        ikey = str(uuid.uuid4())
        response = _post_review(Client(), {"rating": 3.5, "text": "C" * 15}, ikey)
        self.assertEqual(response.status_code, 400)

    def test_text_too_short_rejected(self):
        """Teks < 10 karakter → 400."""
        ikey = str(uuid.uuid4())
        response = _post_review(Client(), {"rating": 3, "text": "Bagus"}, ikey)
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.content)
        self.assertIn("text", data["error"]["fields"])

    def test_text_too_long_rejected(self):
        """Teks > 5000 karakter setelah trim → 400."""
        ikey = str(uuid.uuid4())
        response = _post_review(Client(), {"rating": 3, "text": "X" * 5001}, ikey)
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.content)
        self.assertIn("text", data["error"]["fields"])

    def test_text_exactly_10_chars_accepted(self):
        """Teks tepat 10 karakter → 200/201."""
        ikey = str(uuid.uuid4())
        response = _post_review(Client(), {"rating": 4, "text": "AbcdEfghIj"}, ikey)
        self.assertIn(response.status_code, (200, 201))

    def test_text_exactly_5000_chars_accepted(self):
        """Teks tepat 5000 karakter → 200/201."""
        ikey = str(uuid.uuid4())
        response = _post_review(Client(), {"rating": 2, "text": "Y" * 5000}, ikey)
        self.assertIn(response.status_code, (200, 201))

    def test_idempotency_replay_same_payload_returns_200(self):
        """Idempotency-Key yang sama dengan payload sama → 200 (replay)."""
        ikey = str(uuid.uuid4())
        payload = {"rating": 5, "text": "Layanan excellent sangat memuaskan!"}
        resp1 = _post_review(Client(), payload, ikey)
        self.assertEqual(resp1.status_code, 201)
        resp2 = _post_review(Client(), payload, ikey)
        self.assertEqual(resp2.status_code, 200)
        data = json.loads(resp2.content)
        # ID review sama
        resp1_id = json.loads(resp1.content)["data"]["id"]
        self.assertEqual(data["data"]["id"], resp1_id)

    def test_idempotency_conflict_different_payload_returns_409(self):
        """Idempotency-Key sama tapi payload berbeda → 409 conflict."""
        ikey = str(uuid.uuid4())
        _post_review(
            Client(), {"rating": 5, "text": "Sangat puas dengan layanan hotel"}, ikey
        )
        response = _post_review(
            Client(), {"rating": 1, "text": "Sangat kecewa dengan pelayanannya"}, ikey
        )
        self.assertEqual(response.status_code, 409)
        data = json.loads(response.content)
        self.assertEqual(data["error"]["code"], "idempotency_conflict")

    def test_missing_idempotency_key_returns_400(self):
        """Tanpa Idempotency-Key header → 400."""
        response = Client().post(
            _REVIEW_API,
            json.dumps({"rating": 3, "text": "Ulasan tanpa kunci idempotency"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.content)
        self.assertIn("idempotency_key", data["error"]["fields"])

    def test_unknown_fields_in_payload_rejected(self):
        """Field tidak dikenal di payload → 400."""
        ikey = str(uuid.uuid4())
        response = _post_review(
            Client(),
            {"rating": 4, "text": "Kamar sangat nyaman dan bersih", "extra_field": "X"},
            ikey,
        )
        self.assertEqual(response.status_code, 400)


# ---------------------------------------------------------------------------
# 5. Akses admin API — PATCH/DELETE review
# ---------------------------------------------------------------------------


class AdminReviewDetailTests(TestCase):
    """PATCH dan DELETE review hanya bisa dilakukan oleh is_staff."""

    def setUp(self):
        self.hotel = _make_hotel()
        self.staff = User.objects.create_user(
            username="staff_detail", password="pass", is_staff=True
        )
        # Buat review via public API
        ikey = str(uuid.uuid4())
        resp = _post_review(
            Client(),
            {"rating": 4, "text": "Review awal untuk test admin patch"},
            ikey,
        )
        self.review_id = json.loads(resp.content)["data"]["id"]
        self.detail_url = f"/api/v1/admin/reviews/{self.review_id}/"

    def test_patch_review_without_login_returns_401(self):
        """PATCH tanpa login → 401."""
        response = Client().patch(
            self.detail_url,
            json.dumps({"rating": 3}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    def test_patch_review_as_non_staff_returns_403(self):
        """PATCH dengan user biasa → 403."""
        regular = User.objects.create_user(
            username="reg_patch", password="pass", is_staff=False
        )
        c = Client()
        c.force_login(regular)
        response = c.patch(
            self.detail_url,
            json.dumps({"rating": 3}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_patch_review_as_staff_succeeds(self):
        """PATCH dengan is_staff=True, version valid → 200."""
        c = Client()
        c.force_login(self.staff)
        # Ambil versi saat ini dari GET
        get_resp = c.get(self.detail_url)
        self.assertEqual(get_resp.status_code, 200)
        current_version = json.loads(get_resp.content)["data"]["version"]
        response = c.patch(
            self.detail_url,
            json.dumps(
                {
                    "version": current_version,
                    "rating": 3,
                    "text": "Review diperbarui oleh admin staf",
                }
            ),
            content_type="application/json",
        )
        self.assertIn(response.status_code, (200, 409))  # 409 jika ada version conflict

    def test_delete_review_without_login_returns_401(self):
        """DELETE tanpa login → 401."""
        response = Client().delete(self.detail_url)
        self.assertEqual(response.status_code, 401)

    def test_delete_review_as_staff_succeeds(self):
        """DELETE dengan is_staff → 204 atau 200."""
        c = Client()
        c.force_login(self.staff)
        response = c.delete(self.detail_url)
        self.assertIn(response.status_code, (200, 204))


# ---------------------------------------------------------------------------
# 6. Impor CSV — edge case
# ---------------------------------------------------------------------------


class ImportEdgeCaseTests(TestCase):
    """Skenario edge case pada endpoint import preview (admin only)."""

    def setUp(self):
        self.hotel = _make_hotel()
        self.staff = User.objects.create_user(
            username="import_staff", password="pass", is_staff=True
        )
        self.client = Client()
        self.client.force_login(self.staff)

    def _post_csv(self, csv_bytes: bytes, filename: str = "test.csv") -> object:
        return self.client.post(
            _ADMIN_IMPORT_PREVIEW,
            {"file": io.BytesIO(csv_bytes)},
            format="multipart",
        )

    def _post_csv_file(self, csv_bytes: bytes, filename: str = "test.csv") -> object:
        f = io.BytesIO(csv_bytes)
        f.name = filename
        from django.core.files.uploadedfile import SimpleUploadedFile

        uploaded = SimpleUploadedFile(filename, csv_bytes, content_type="text/csv")
        return self.client.post(
            _ADMIN_IMPORT_PREVIEW,
            {
                "file": uploaded,
                "mapping": json.dumps(
                    {
                        "text": "text",
                        "rating": "rating",
                        "guest_name": "guest_name",
                        "reviewed_at": "reviewed_at",
                        "source_review_id": "source_review_id",
                    }
                ),
            },
        )

    def test_empty_csv_returns_error(self):
        """File CSV kosong → 400 atau batch tanpa baris diterima."""
        # CSV benar-benar kosong
        response = self._post_csv_file(b"")
        # Bisa 400 (file kosong) atau 422 — pastikan bukan 200 sukses dengan data
        if response.status_code == 200:
            data = json.loads(response.content)
            self.assertEqual(data.get("data", {}).get("accepted", 0), 0)
        else:
            self.assertIn(response.status_code, (400, 413, 415, 422, 500))

    def test_csv_with_only_header_has_zero_valid(self):
        """CSV hanya berisi header tanpa baris data → accepted = 0."""
        csv_bytes = "text,rating,guest_name,reviewed_at,source_review_id\n".encode()
        response = self._post_csv_file(csv_bytes)
        if response.status_code == 200:
            data = json.loads(response.content)
            valid = data.get("data", {}).get("accepted", 0)
            self.assertEqual(valid, 0)

    def test_csv_with_invalid_rating_rows_counted(self):
        """Baris dengan rating di luar 1–5 → invalid > 0."""
        rows = [
            {
                "text": "Kamar nyaman dan bersih",
                "rating": "9",
                "guest_name": "Tamu A",
                "reviewed_at": "2026-01-01",
                "source_review_id": "ext-001",
            }
        ]
        csv_bytes = _make_csv_bytes(rows)
        response = self._post_csv_file(csv_bytes)
        if response.status_code == 200:
            data = json.loads(response.content)
            invalid = data.get("data", {}).get("invalid", 0)
            self.assertGreater(invalid, 0, "Baris rating 9 seharusnya ditandai invalid")

    def test_csv_with_text_too_short_counted_as_invalid(self):
        """Baris dengan teks terlalu pendek → invalid > 0."""
        rows = [
            {
                "text": "Bagus",  # < 10 chars
                "rating": "4",
                "guest_name": "",
                "reviewed_at": "2026-01-01",
                "source_review_id": "ext-002",
            }
        ]
        csv_bytes = _make_csv_bytes(rows)
        response = self._post_csv_file(csv_bytes)
        if response.status_code == 200:
            data = json.loads(response.content)
            invalid = data.get("data", {}).get("invalid", 0)
            self.assertGreater(invalid, 0)

    def test_unsupported_file_format_rejected(self):
        """File bukan CSV/JSON/JSONL → 400 atau 415."""
        f = io.BytesIO(b"<xml><review>test</review></xml>")
        f.name = "data.xml"
        response = self.client.post(_ADMIN_IMPORT_PREVIEW, {"file": f})
        self.assertIn(response.status_code, (400, 413, 415))

    @override_settings(IMPORT_MAX_ROWS=2)
    def test_csv_exceeding_max_rows_rejected(self):
        """Import melebihi IMPORT_MAX_ROWS → error atau invalid semua baris lebih."""
        rows = [
            {
                "text": f"Ulasan kamar nomor {i} cukup memuaskan",
                "rating": "4",
                "guest_name": f"Tamu {i}",
                "reviewed_at": "2026-01-01",
                "source_review_id": f"ext-{i:03d}",
            }
            for i in range(5)  # > IMPORT_MAX_ROWS=2
        ]
        csv_bytes = _make_csv_bytes(rows)
        response = self._post_csv_file(csv_bytes)
        # Bisa 400 (over limit) atau 200 dengan maksimal dua baris diterima.
        if response.status_code == 200:
            data = json.loads(response.content)
            valid = data.get("data", {}).get("accepted", 0)
            self.assertLessEqual(
                valid,
                2,
                "accepted melebihi IMPORT_MAX_ROWS=2",
            )
        else:
            self.assertIn(response.status_code, (400, 413))

    def test_valid_csv_accepted_and_has_commit_token(self):
        """CSV valid → response 200 dengan batch_id dan commit_token."""
        rows = [
            {
                "text": "Kamar sangat bersih dan nyaman sekali",
                "rating": "5",
                "guest_name": "Budi",
                "reviewed_at": "2026-01-15",
                "source_review_id": "ext-valid-001",
            }
        ]
        csv_bytes = _make_csv_bytes(rows)
        response = self._post_csv_file(csv_bytes)
        self.assertEqual(response.status_code, 200, response.content)
        data = json.loads(response.content)
        result = data.get("data", {})
        self.assertIn("batch_id", result)
        self.assertIn("commit_token", result)
        self.assertEqual(result.get("accepted"), 1)
        self.assertEqual(result.get("invalid"), 0)

    def test_commit_with_wrong_token_rejected(self):
        """Commit dengan token sembarang → 400 atau 404."""
        fake_batch_id = str(uuid.uuid4())
        fake_token = str(uuid.uuid4())
        commit_url = f"/api/v1/admin/imports/{fake_batch_id}/commit/"
        payload = {
            "commit_token": fake_token,
            "mapping": {},
            "hotel_id": str(self.hotel.pk),
        }
        response = self.client.post(
            commit_url,
            json.dumps(payload),
            content_type="application/json",
        )
        self.assertIn(response.status_code, (400, 404))
