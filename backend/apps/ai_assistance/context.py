"""Grounding context for AI actions.

An action never queries the database itself — it receives a *context* object that
has already gathered the human-entered facts it is allowed to reason over. This
keeps grounding in one place (so drafts stay traceable and can't reference data
outside the inspection) and makes actions trivially unit-testable.
"""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from apps.inspections.models import Inspection
from shared.exceptions import NotFound


@dataclass
class InspectionContext:
    """Everything an inspection-scoped action is allowed to reason over."""

    inspection: Inspection
    findings: list

    @property
    def organization_id(self) -> UUID:
        return self.inspection.organization_id

    @property
    def valid_finding_ids(self) -> set[str]:
        return {str(f.id) for f in self.findings}


def build_inspection_context(*, organization_id: UUID, inspection_id: UUID) -> InspectionContext:
    inspection = (
        Inspection.objects.filter(id=inspection_id, organization_id=organization_id)
        .prefetch_related("findings", "responses")
        .select_related("property", "customer")
        .first()
    )
    if inspection is None:
        raise NotFound("Inspection not found.")
    return InspectionContext(inspection=inspection, findings=list(inspection.findings.all()))
