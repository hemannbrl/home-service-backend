"""Cross-cutting HTTP views that don't belong to a single domain."""
from django.conf import settings
from django.db import connection
from django.http import JsonResponse


def health_check(request):
    """Liveness/readiness probe.

    Confirms the process is up and its critical dependencies — the database and the
    Redis broker — are reachable. Returns 503 if any dependency check fails so load
    balancers can drain the instance (HSI-34).
    """
    checks = {"app": "ok"}
    status = 200

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        checks["database"] = "ok"
    except Exception:  # noqa: BLE001 - probe must never raise
        checks["database"] = "error"
        status = 503

    # Redis is the Celery broker; if it's down, async work silently piles up.
    try:
        import redis

        client = redis.from_url(settings.CELERY_BROKER_URL, socket_connect_timeout=2)
        client.ping()
        checks["redis"] = "ok"
    except Exception:  # noqa: BLE001
        checks["redis"] = "error"
        status = 503

    return JsonResponse(
        {"status": "ok" if status == 200 else "degraded", "checks": checks}, status=status
    )
