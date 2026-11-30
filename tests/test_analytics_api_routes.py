from django.test import SimpleTestCase
from django.urls import reverse


class AnalyticsApiRouteTests(SimpleTestCase):
    def test_staff_analytics_api_routes_match_contract(self):
        expected_paths = {
            "summary": "/api/v1/admin/analytics/summary/",
            "aspects": "/api/v1/admin/analytics/aspects/",
            "trends": "/api/v1/admin/analytics/trends/",
            "by_rating": "/api/v1/admin/analytics/by-rating/",
        }

        for route_name, expected_path in expected_paths.items():
            with self.subTest(route=route_name):
                self.assertEqual(reverse(f"analytics_api:{route_name}"), expected_path)
