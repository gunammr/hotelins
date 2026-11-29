import json
from io import StringIO
import tempfile
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.db import IntegrityError, OperationalError
from django.test import SimpleTestCase
from django.utils import timezone
from ml.inference import ModelLoadError

from apps.analysis.worker import read_worker_status, run_worker, write_worker_status


class WorkerHealthTests(SimpleTestCase):
    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.status_path = Path(temporary_directory.name) / "worker-status.json"
        status_path_patcher = patch(
            "apps.analysis.worker.WORKER_STATUS_PATH", self.status_path
        )
        status_path_patcher.start()
        self.addCleanup(status_path_patcher.stop)

    def _write_status(self, heartbeat_at, model_loaded, error_code=None):
        self.status_path.write_text(
            json.dumps(
                {
                    "heartbeat_at": heartbeat_at.isoformat(),
                    "model_loaded": model_loaded,
                    "error_code": error_code,
                }
            ),
            encoding="utf-8",
        )

    def _run_check(self, database_error=None):
        stdout = StringIO()
        stderr = StringIO()
        with patch(
            "apps.analysis.management.commands.check_worker.connection.ensure_connection",
            side_effect=database_error,
        ):
            try:
                call_command(
                    "check_worker",
                    stdout=stdout,
                    stderr=stderr,
                    skip_checks=True,
                )
            except SystemExit as exc:
                exit_code = exc.code
            else:
                exit_code = 0
        stdout.seek(0)
        stderr.seek(0)
        return exit_code, stdout.read(), stderr.read()

    def test_check_worker_accepts_fresh_heartbeat_and_loaded_model(self):
        write_worker_status(model_loaded=True)

        exit_code, stdout, stderr = self._run_check()

        self.assertEqual(exit_code, 0)
        self.assertIn("Worker ready.", stdout)
        self.assertEqual(stderr, "")

    def test_check_worker_fails_when_heartbeat_is_stale(self):
        self._write_status(
            timezone.now() - timedelta(seconds=301),
            model_loaded=True,
        )

        exit_code, _, stderr = self._run_check()

        self.assertEqual(exit_code, 1)
        self.assertIn("heartbeat_stale", stderr)

    def test_check_worker_fails_when_database_is_unavailable(self):
        write_worker_status(model_loaded=True)

        exit_code, _, stderr = self._run_check(
            database_error=OperationalError("database unavailable")
        )

        self.assertEqual(exit_code, 1)
        self.assertIn("database_unavailable", stderr)

    def test_check_worker_fails_when_model_is_not_loaded(self):
        write_worker_status(model_loaded=False, error_code="model_missing")

        exit_code, _, stderr = self._run_check()

        self.assertEqual(exit_code, 1)
        self.assertIn("model_missing", stderr)

    def test_check_worker_fails_when_heartbeat_is_missing(self):
        exit_code, _, stderr = self._run_check()

        self.assertEqual(exit_code, 1)
        self.assertIn("heartbeat_missing", stderr)

    def test_worker_records_model_missing_status(self):
        with (
            patch(
                "apps.analysis.worker.load_worker_predictor",
                side_effect=ModelLoadError("model_missing", "bundle unavailable"),
            ),
            patch("apps.analysis.worker.process_next_job") as process_next_job,
            patch(
                "apps.analysis.worker.time.sleep",
                side_effect=RuntimeError("stop worker loop"),
            ),
        ):
            with self.assertRaisesRegex(RuntimeError, "stop worker loop"):
                run_worker()

        process_next_job.assert_not_called()
        status = read_worker_status()

        self.assertIsNotNone(status)
        self.assertFalse(status.model_loaded)
        self.assertEqual(status.error_code, "model_missing")

    def test_worker_records_loaded_model_status(self):
        with (
            patch("apps.analysis.worker.load_worker_predictor"),
            patch(
                "apps.analysis.worker.process_next_job",
                return_value=False,
            ),
            patch(
                "apps.analysis.worker.time.sleep",
                side_effect=RuntimeError("stop worker loop"),
            ),
        ):
            with self.assertRaisesRegex(RuntimeError, "stop worker loop"):
                run_worker()

        status = read_worker_status()

        self.assertIsNotNone(status)
        self.assertTrue(status.model_loaded)
        self.assertIsNone(status.error_code)

    def test_worker_retries_after_operational_database_error(self):
        with (
            patch("apps.analysis.worker.load_worker_predictor"),
            patch(
                "apps.analysis.worker.process_next_job",
                side_effect=OperationalError("temporary connection failure"),
            ) as process_next_job,
            patch(
                "apps.analysis.worker.time.sleep",
                side_effect=RuntimeError("stop worker loop"),
            ),
        ):
            with self.assertLogs("apps.analysis.worker", level="ERROR"):
                with self.assertRaisesRegex(RuntimeError, "stop worker loop"):
                    run_worker()

        process_next_job.assert_called_once()
        status = read_worker_status()

        self.assertIsNotNone(status)
        self.assertTrue(status.model_loaded)
        self.assertEqual(status.error_code, "database_unavailable")

    def test_worker_stops_on_non_operational_database_error(self):
        with (
            patch("apps.analysis.worker.load_worker_predictor"),
            patch(
                "apps.analysis.worker.process_next_job",
                side_effect=IntegrityError("constraint violation"),
            ) as process_next_job,
        ):
            with self.assertLogs("apps.analysis.worker", level="ERROR"):
                with self.assertRaisesRegex(IntegrityError, "constraint violation"):
                    run_worker()

        process_next_job.assert_called_once()
        status = read_worker_status()

        self.assertIsNotNone(status)
        self.assertTrue(status.model_loaded)
        self.assertEqual(status.error_code, "database_error")
