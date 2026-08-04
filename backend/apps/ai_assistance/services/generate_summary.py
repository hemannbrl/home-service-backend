"""Generate a draft executive summary for an inspection.

Thin service over the AI action framework: it assembles the inspection context
and runs the registered executive-summary action. Kept as a named service so the
API and callers have a stable entry point.
"""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from shared.exceptions import NotFound

from ..actions import get_action
from ..context import build_inspection_context
from ..models import AIRequest, AIRequestKind


@dataclass(frozen=True)
class GenerateSummaryCommand:
    organization_id: UUID
    inspection_id: UUID
    requested_by_id: UUID | None = None


def generate_summary(command: GenerateSummaryCommand) -> AIRequest:
    context = build_inspection_context(
        organization_id=command.organization_id, inspection_id=command.inspection_id
    )
    return get_action(AIRequestKind.EXECUTIVE_SUMMARY).run(
        context=context, requested_by_id=command.requested_by_id
    )


@transaction.atomic
def accept_ai_request(*, request_id: UUID, organization_id: UUID, accepted_by_id: UUID) -> AIRequest:
    ai_request = (
        AIRequest.objects.select_for_update()
        .filter(id=request_id, organization_id=organization_id)
        .first()
    )
    if ai_request is None:
        raise NotFound("AI request not found.")
    ai_request.accepted = True
    ai_request.accepted_by_id = accepted_by_id
    ai_request.accepted_at = timezone.now()
    ai_request.save(update_fields=["accepted", "accepted_by", "accepted_at", "updated_at"])
    return ai_request
