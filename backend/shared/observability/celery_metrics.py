"""Prometheus metrics for Celery workers.

The web tier already exposes request/latency/DB metrics via django-prometheus at
``/metrics/``. Workers have no request cycle, so this module wires Celery's signals
to Prometheus instruments and (optionally) starts a tiny metrics HTTP server inside
each worker process so a Prometheus scraper can read task throughput, failures, and
runtime — closing the "Celery queue depth / task duration" observability gap noted
in DEPLOYMENT.md.

Enable the per-worker exporter by setting ``CELERY_METRICS_PORT`` (e.g. 9808) in the
worker's environment. Importing this module always registers the signal handlers;
it never raises if prometheus_client is unavailable.
"""
from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)

try:
    from prometheus_client import Counter, Histogram, start_http_server

    _AVAILABLE = True
except Exception:  # noqa: BLE001 - metrics are best-effort, never fatal
    _AVAILABLE = False
    logger.warning("prometheus_client not installed; Celery metrics disabled")

if _AVAILABLE:
    from celery.signals import (
        task_failure,
        task_postrun,
        task_retry,
        task_success,
        worker_process_init,
    )

    TASK_RUNTIME = Histogram(
        "celery_task_runtime_seconds",
        "Celery task execution time",
        ["task"],
        buckets=(0.05, 0.1, 0.5, 1, 2, 5, 10, 30, 60, 120, 300),
    )
    TASK_SUCCEEDED = Counter("celery_task_succeeded_total", "Tasks completed OK", ["task"])
    TASK_FAILED = Counter("celery_task_failed_total", "Tasks that raised", ["task"])
    TASK_RETRIED = Counter("celery_task_retried_total", "Task retries", ["task"])

    @task_postrun.connect
    def _observe_runtime(sender=None, **kwargs):
        runtime = getattr(getattr(sender, "request", None), "runtime", None)
        if runtime is not None:
            TASK_RUNTIME.labels(task=getattr(sender, "name", "unknown")).observe(runtime)

    @task_success.connect
    def _on_success(sender=None, **kwargs):
        TASK_SUCCEEDED.labels(task=getattr(sender, "name", "unknown")).inc()

    @task_failure.connect
    def _on_failure(sender=None, **kwargs):
        TASK_FAILED.labels(task=getattr(sender, "name", "unknown")).inc()

    @task_retry.connect
    def _on_retry(sender=None, **kwargs):
        TASK_RETRIED.labels(task=getattr(sender, "name", "unknown")).inc()

    @worker_process_init.connect
    def _start_exporter(**kwargs):
        port = os.environ.get("CELERY_METRICS_PORT")
        if not port:
            return
        try:
            start_http_server(int(port))
            logger.info("Celery Prometheus exporter listening on :%s", port)
        except Exception as exc:  # noqa: BLE001
            logger.warning("could not start Celery metrics exporter: %s", exc)
