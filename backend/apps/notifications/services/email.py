"""Email sending.

Uses Django's configured email backend (console in dev, SMTP/Postmark/SES in prod).
Every send is recorded as a Notification for observability and retry.
"""
from __future__ import annotations

import logging

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from ..models import Notification, NotificationStatus

logger = logging.getLogger(__name__)


def send_email(
    *, organization_id, recipient_email: str, subject: str, body: str, dedupe_key: str | None = None
) -> Notification:
    # HSI-20: if a notification with this key was already sent, skip re-sending.
    if dedupe_key:
        existing = Notification.objects.filter(dedupe_key=dedupe_key).first()
        if existing is not None:
            if existing.status == NotificationStatus.SENT:
                return existing
            notification = existing
        else:
            notification = Notification.objects.create(
                organization_id=organization_id,
                recipient_email=recipient_email,
                subject=subject,
                body=body,
                status=NotificationStatus.QUEUED,
                dedupe_key=dedupe_key,
            )
    else:
        notification = Notification.objects.create(
            organization_id=organization_id,
            recipient_email=recipient_email,
            subject=subject,
            body=body,
            status=NotificationStatus.QUEUED,
        )
    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@example.com"),
            recipient_list=[recipient_email],
            fail_silently=False,
        )
        notification.status = NotificationStatus.SENT
        notification.sent_at = timezone.now()
        notification.save(update_fields=["status", "sent_at", "updated_at"])
    except Exception as exc:  # noqa: BLE001
        logger.exception("Email send failed to %s", recipient_email)
        notification.status = NotificationStatus.FAILED
        notification.error = str(exc)[:500]
        notification.save(update_fields=["status", "error", "updated_at"])
        raise
    return notification
