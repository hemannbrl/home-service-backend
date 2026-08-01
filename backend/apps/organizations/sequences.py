"""Race-safe per-organization sequence allocation (HSI-11)."""
from __future__ import annotations

from uuid import UUID

from django.db import transaction

from .models import OrgSequence


def next_sequence_value(*, organization_id: UUID, key: str) -> int:
    """Atomically allocate the next value for (organization, key).

    Must be called within a transaction. The counter row is created on first use
    and locked with ``select_for_update`` while incremented, serializing concurrent
    allocations for the same organization + key.
    """
    OrgSequence.objects.get_or_create(organization_id=organization_id, key=key)
    with transaction.atomic():
        seq = (
            OrgSequence.objects.select_for_update()
            .get(organization_id=organization_id, key=key)
        )
        seq.value += 1
        seq.save(update_fields=["value"])
        return seq.value
