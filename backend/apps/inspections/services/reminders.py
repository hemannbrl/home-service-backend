"""Appointment reminders for upcoming scheduled inspections."""
from __future__ import annotations

from datetime import timedelta

from django.utils import timezone

from shared.events import record_event

from ..enums import InspectionStatus
from ..models import Inspection


def send_due_reminders(within_hours: int = 24) -> int:
    """Email a reminder for inspections happening within the window that haven't
    been reminded yet. Returns how many were sent. Idempotent via reminder_sent_at."""
    now = timezone.now()
    horizon = now + timedelta(hours=within_hours)
    due = Inspection.objects.select_related("customer", "property").filter(
        scheduled_at__gte=now,
        scheduled_at__lte=horizon,
        reminder_sent_at__isnull=True,
    ).exclude(status__in=[InspectionStatus.PUBLISHED, InspectionStatus.CANCELLED])

    sent = 0
    for inspection in due:
        email = getattr(inspection.customer, "email", "")
        if email:
            record_event(
                event_type="inspection.reminder",
                payload={
                    "recipient_email": email,
                    "recipient_phone": getattr(inspection.customer, "phone", ""),
                    "reference": inspection.reference,
                    "scheduled_at": inspection.scheduled_at.isoformat(),
                    "property_address": getattr(inspection.property, "address_line1", ""),
                },
                organization_id=inspection.organization_id,
            )
        inspection.reminder_sent_at = now
        inspection.save(update_fields=["reminder_sent_at", "updated_at"])
        sent += 1
    return sent
