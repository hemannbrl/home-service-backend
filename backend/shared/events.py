"""Transactional outbox writer.

Domain services call ``record_event`` inside their own ``transaction.atomic`` block
so the event row commits atomically with the state change. A background drainer
(notifications app) publishes pending rows. Kept in ``shared`` so any app can emit
without importing the notifications app directly.
"""
from __future__ import annotations

from django.db import transaction


def record_event(*, event_type: str, payload: dict, organization_id=None):
    """Append an event to the transactional outbox.

    Must be called within an active transaction (the caller's state-change atomic
    block) to get the outbox guarantee.
    """
    from apps.notifications.models import OutboxEvent

    event = OutboxEvent.objects.create(
        event_type=event_type,
        payload=payload,
        organization_id=organization_id,
    )

    # Nudge the async drainer once the surrounding transaction commits. If the nudge
    # is lost, the periodic drain still picks the row up — the row is the guarantee.
    def _enqueue():
        from apps.notifications.tasks import process_outbox_event

        process_outbox_event.delay(str(event.id))

    transaction.on_commit(_enqueue)
    return event
