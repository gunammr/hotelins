"""F3 (A4 Gek): bukti render templates/base.html dan resolusi {% static %}.

Tidak mengklaim seluruh 14 halaman teruji — hanya fondasi render base + static.
"""

from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.contrib.messages.storage.fallback import FallbackStorage
from django.contrib.staticfiles import finders
from django.template.loader import render_to_string
from django.templatetags.static import static
from django.test import RequestFactory, SimpleTestCase


def _request_with_messages(path: str = "/"):
    """Request minimal agar context processor auth/messages/request aman."""
    request = RequestFactory().get(path)
    request.user = AnonymousUser()
    request.session = {}
    request._messages = FallbackStorage(request)
    return request


class BaseTemplateRenderTests(SimpleTestCase):
    """Render engine Django untuk base.html (DoD closeout F3)."""

    def test_base_html_renders_skip_link_demo_and_labeled_form(self):
        html = render_to_string(
            "base.html",
            {"demo_banner": True},
            request=_request_with_messages(),
        )

        self.assertIn("Lewati ke konten utama", html)
        self.assertIn('href="#main"', html)
        self.assertIn("Data DEMO", html)
        self.assertIn("bukan data operasional", html)
        self.assertIn('for="id_guest_name"', html)
        self.assertIn('id="id_guest_name"', html)
        self.assertIn('for="id_rating"', html)
        self.assertIn('id="id_rating"', html)
        self.assertIn('for="id_text"', html)
        self.assertIn('id="id_text"', html)
        self.assertIn("hi-status--tidak-disebut", html)
        self.assertIn("hi-loading", html)
        self.assertIn("hi-empty", html)
        self.assertIn("hi-error", html)

    def test_base_html_emits_local_static_urls_not_cdn(self):
        html = render_to_string(
            "base.html",
            {"demo_banner": False},
            request=_request_with_messages(),
        )

        bootstrap_css = static("vendor/bootstrap/5.3.3/bootstrap.min.css")
        tokens_css = static("css/tokens.css")
        bootstrap_js = static("vendor/bootstrap/5.3.3/bootstrap.bundle.min.js")

        self.assertIn(bootstrap_css, html)
        self.assertIn(tokens_css, html)
        self.assertIn(bootstrap_js, html)
        self.assertNotIn("cdn.jsdelivr.net", html)
        self.assertNotIn("cdnjs.cloudflare.com", html)
        self.assertNotIn("unpkg.com", html)


class StaticFilesResolutionTests(SimpleTestCase):
    """Finder Django menemukan aset F3 di static/ proyek."""

    EXPECTED = (
        "css/tokens.css",
        "vendor/bootstrap/5.3.3/bootstrap.min.css",
        "vendor/bootstrap/5.3.3/bootstrap.bundle.min.js",
        "vendor/chart.js/4.4.6/chart.umd.min.js",
        "vendor/MANIFEST.json",
    )

    def test_staticfiles_dirs_includes_project_static(self):
        project_static = Path(settings.BASE_DIR) / "static"
        configured = [Path(path) for path in settings.STATICFILES_DIRS]
        self.assertIn(project_static, configured)

    def test_static_tag_paths_and_finders_resolve_f3_assets(self):
        for relative in self.EXPECTED:
            with self.subTest(asset=relative):
                url = static(relative)
                self.assertIn(relative, url)

                found = finders.find(relative)
                self.assertIsNotNone(found, f"finder miss: {relative}")
                self.assertTrue(
                    Path(found).is_file(),
                    f"missing file for {relative}: {found}",
                )
