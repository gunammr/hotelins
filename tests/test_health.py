from unittest.mock import patch

from django.db import OperationalError
from django.test import SimpleTestCase, TestCase
from django.urls import reverse


class HealthEndpointTests(SimpleTestCase):
    def test_live_endpoint_does_not_check_database(self):
        with patch("config.health_views.connections") as connections:
            response = self.client.get(reverse("health:live"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        connections.__getitem__.assert_not_called()

    @patch("config.health_views.MigrationExecutor")
    @patch("config.health_views.connections")
    def test_ready_endpoint_reports_healthy_database(self, connections, executor):
        connection = connections.__getitem__.return_value
        executor.return_value.migration_plan.return_value = []

        response = self.client.get(reverse("health:ready"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        connection.ensure_connection.assert_called_once_with()

    @patch("config.health_views.connections")
    def test_ready_endpoint_reports_database_failure(self, connections):
        connections.__getitem__.return_value.ensure_connection.side_effect = (
            OperationalError("connection unavailable")
        )

        response = self.client.get(reverse("health:ready"))

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {"status": "unavailable", "reason": "database_unavailable"},
        )

    @patch("config.health_views.MigrationExecutor")
    @patch("config.health_views.connections")
    def test_ready_endpoint_rejects_pending_migrations(self, connections, executor):
        executor.return_value.migration_plan.return_value = [object()]

        response = self.client.get(reverse("health:ready"))

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {"status": "unavailable", "reason": "migrations_pending"},
        )


class DatabaseReadinessIntegrationTests(TestCase):
    def test_ready_endpoint_accepts_migrated_postgresql(self):
        response = self.client.get(reverse("health:ready"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
