"""Record audit events from inspection lifecycle signals.

Signals fire on commit, so audit rows are written only for changes that actually
happened. Request-scoped context (request_id/ip) isn't available here; the API layer
can add richer audit entries where it has the request.
"""
from __future__ import annotations

from django.dispatch import receiver

from apps.inspections.events import (
    inspection_approved,
    inspection_published,
    inspection_submitted,
)
from apps.inspections.models import Inspection

from .services import record_audit


def _audit_inspection(inspection_id, action):
    inspection = Inspection.objects.filter(id=inspection_id).first()
    if inspection is None:
        return
    record_audit(
        action=action,
        organization_id=inspection.organization_id,
        object_type="inspection",
        object_id=inspection.id,
        metadata={"reference": inspection.reference, "status": inspection.status},
    )


@receiver(inspection_submitted)
def _on_submitted(sender, inspection_id, **kwargs):
    _audit_inspection(inspection_id, "inspection.submitted")


@receiver(inspection_approved)
def _on_approved(sender, inspection_id, **kwargs):
    _audit_inspection(inspection_id, "inspection.approved")


@receiver(inspection_published)
def _on_published(sender, inspection_id, **kwargs):
    _audit_inspection(inspection_id, "inspection.published")
