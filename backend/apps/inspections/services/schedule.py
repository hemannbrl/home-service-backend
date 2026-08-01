"""Schedule / reschedule an inspection."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from django.db import transaction

from shared.events import record_event
from shared.exceptions import NotFound, ValidationError

from ..models import Inspection


@dataclass(frozen=True)
class ScheduleCommand:
    organization_id: UUID
    inspection_id: UUID
    scheduled_at: datetime
    duration_minutes: int = 60
    assigned_to_id: UUID | None = None


@transaction.atomic
def schedule_inspection(command: ScheduleCommand) -> Inspection:
    inspection = (
        Inspection.objects.select_for_update()
        .select_related("customer", "property")
        .filter(id=command.inspection_id, organization_id=command.organization_id)
        .first()
    )
    if inspection is None:
        raise NotFound("Inspection not found.")
    if command.scheduled_at is None:
        raise ValidationError("A scheduled time is required.")

    duration = command.duration_minutes or 60
    if not (15 <= duration <= 1440):
        raise ValidationError("Duration must be between 15 minutes and 24 hours.")

    was_scheduled = inspection.scheduled_at is not None
    changed_time = inspection.scheduled_at != command.scheduled_at
    inspection.scheduled_at = command.scheduled_at
    inspection.duration_minutes = duration
    if command.assigned_to_id is not None:
        inspection.assigned_to_id = command.assigned_to_id
    # BUG-4: a new time needs a fresh reminder.
    if changed_time:
        inspection.reminder_sent_at = None
    inspection.save(update_fields=[
        "scheduled_at", "duration_minutes", "assigned_to", "reminder_sent_at", "updated_at",
    ])

    # Notify the customer of the (new) time if we have their email.
    email = getattr(inspection.customer, "email", "")
    if email:
        record_event(
            event_type="inspection.scheduled",
            payload={
                "recipient_email": email,
                "recipient_phone": getattr(inspection.customer, "phone", ""),
                "reference": inspection.reference,
                "scheduled_at": command.scheduled_at.isoformat(),
                "rescheduled": was_scheduled,
                "property_address": getattr(inspection.property, "address_line1", ""),
            },
            organization_id=command.organization_id,
        )
    return inspection
