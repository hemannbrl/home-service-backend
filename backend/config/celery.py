"""Celery application definition."""
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

app = Celery("home_service")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

# Register Prometheus metrics for task throughput/failures/runtime (best-effort;
# never fatal). Set CELERY_METRICS_PORT in a worker's env to expose them for scrape.
import shared.observability.celery_metrics  # noqa: E402,F401


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f"Request: {self.request!r}")
