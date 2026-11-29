import logging

from django.db import DatabaseError, connections
from django.db.migrations.executor import MigrationExecutor
from django.http import JsonResponse
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)


@require_GET
def live(request):
    return JsonResponse({"status": "ok"})


@require_GET
def ready(request):
    connection = connections["default"]
    try:
        connection.ensure_connection()
        executor = MigrationExecutor(connection)
        pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
    except DatabaseError as exc:
        logger.warning(
            "Readiness check failed: database error (%s)", type(exc).__name__
        )
        return JsonResponse(
            {"status": "unavailable", "reason": "database_unavailable"},
            status=503,
        )

    if pending:
        return JsonResponse(
            {"status": "unavailable", "reason": "migrations_pending"},
            status=503,
        )
    return JsonResponse({"status": "ok"})
