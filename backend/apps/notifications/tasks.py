"""Outbox drainer tasks."""
from __future__ import annotations

import logging

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from .handlers import dispatch
from .models import OutboxEvent, OutboxStatus

logger = logging.getLogger(__name__)

_MAX_ATTEMPTS = 5       # fast Celery-retry budget before an event is parked as FAILED
_HARD_MAX_ATTEMPTS = 20  # ceiling for the slow requeue path before permanent dead-letter
_SENSITIVE_EVENTS = {
    "report.published", "report.message", "member.invited", "intake.requested",
    "quote.sent", "password.reset_requested", "auth.magic_link", "auth.verify_email",
    "agreement.requested", "review.requested", "report.shared",
}  # carry tokens


@shared_task(bind=True, max_retries=5, default_retry_delay=30)
def process_outbox_event(self, event_id: str):
    with transaction.atomic():
        event = (
            OutboxEvent.objects.select_for_update(skip_locked=True)
            .filter(id=event_id, status=OutboxStatus.PENDING)
            .first()
        )
        if event is None:
            return  # already handled or claimed by another worker

        event.attempts += 1
        try:
            dispatch(event)
            # GROW-4: fan out public events to registered webhooks (best-effort).
            try:
                from apps.api_access.services import dispatch_event_to_webhooks

                dispatch_event_to_webhooks(event)
            except Exception:  # noqa: BLE001
                logger.exception("Webhook dispatch failed for %s", event_id)
            event.status = OutboxStatus.PROCESSED
            event.processed_at = timezone.now()
            event.last_error = ""
            # Drop any sensitive payload (e.g. public token) once delivered.
            if event.event_type in _SENSITIVE_EVENTS:
                event.payload = {"delivered": True}
            event.save()
        except Exception as exc:  # noqa: BLE001
            logger.exception("Outbox event %s failed", event_id)
            event.last_error = str(exc)[:500]
            if event.attempts >= _MAX_ATTEMPTS:
                event.status = OutboxStatus.FAILED
            event.save()
            raise


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def send_email_task(self, *, organization_id, recipient_email, subject, body, dedupe_key=None):
    """HSI-18/20: send one email off the handler path (fan-out) and idempotently
    (a retried task won't re-send if the dedupe_key was already delivered)."""
    from smtplib import SMTPResponseException

    from .services.email import send_email

    try:
        send_email(
            organization_id=organization_id,
            recipient_email=recipient_email,
            subject=subject,
            body=body,
            dedupe_key=dedupe_key,
        )
    except SMTPResponseException as exc:
        # A 5xx is a permanent rejection — bad recipient, unverified sender domain,
        # blocked sender. Retrying can't fix it and only burns the retry budget (and,
        # under eager Celery in dev, blocks the request), so fail fast. The send was
        # already recorded as FAILED on the Notification, visible in the Activity log.
        if exc.smtp_code and exc.smtp_code >= 500:
            logger.warning(
                "Permanent email failure to %s (%s): %s",
                recipient_email, exc.smtp_code, exc.smtp_error,
            )
            return
        raise self.retry(exc=exc) from exc
    except Exception as exc:  # noqa: BLE001
        raise self.retry(exc=exc) from exc


@shared_task
def drain_outbox(limit: int = 200):
    """Periodic safety net: re-enqueue any pending events the nudge missed."""
    pending = OutboxEvent.objects.filter(status=OutboxStatus.PENDING).values_list(
        "id", flat=True
    )[:limit]
    for event_id in pending:
        process_outbox_event.delay(str(event_id))


@shared_task
def requeue_failed_outbox(limit: int = 100):
    """HSI-21: slow recovery path for FAILED events.

    Flips FAILED events back to PENDING (up to a hard attempt ceiling) and
    re-enqueues them, so a transient outage doesn't permanently dead-letter an
    event. Events past the ceiling stay FAILED as a true dead-letter for triage.
    """
    stuck = OutboxEvent.objects.filter(
        status=OutboxStatus.FAILED, attempts__lt=_HARD_MAX_ATTEMPTS
    ).values_list("id", flat=True)[:limit]
    for event_id in stuck:
        OutboxEvent.objects.filter(id=event_id).update(status=OutboxStatus.PENDING)
        process_outbox_event.delay(str(event_id))
