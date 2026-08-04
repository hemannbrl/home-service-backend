"""Homeowner narrative service."""
from __future__ import annotations

from uuid import UUID

from ..actions import get_action
from ..context import build_inspection_context
from ..models import AIRequest, AIRequestKind


def homeowner_narrative(
    *, organization_id: UUID, inspection_id: UUID, requested_by_id: UUID | None = None
) -> AIRequest:
    context = build_inspection_context(organization_id=organization_id, inspection_id=inspection_id)
    return get_action(AIRequestKind.HOMEOWNER_NARRATIVE).run(
        context=context, requested_by_id=requested_by_id
    )
