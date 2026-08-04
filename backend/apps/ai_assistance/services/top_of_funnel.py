"""Top-of-funnel services: parse intake, generate a template, draft marketing,
and confirm a generated template into a real draft template."""
from __future__ import annotations

from uuid import UUID

from django.db import transaction
from django.utils import timezone

from apps.inspection_templates.services.manage_template import (
    CreateTemplateCommand,
    create_template,
)
from shared.exceptions import NotFound, ValidationError

from ..actions import get_action
from ..context import OrgContext
from ..models import AIRequest, AIRequestKind


def parse_intake(
    *, organization_id: UUID, text: str, requested_by_id: UUID | None = None
) -> AIRequest:
    if not (text or "").strip():
        raise ValidationError("Paste the request to parse.")
    return get_action(AIRequestKind.INTAKE_PARSE).run(
        context=OrgContext(organization_id=organization_id),
        payload={"text": text},
        requested_by_id=requested_by_id,
    )


def generate_template(
    *, organization_id: UUID, prompt: str, requested_by_id: UUID | None = None
) -> AIRequest:
    if not (prompt or "").strip():
        raise ValidationError("Describe the template to generate.")
    return get_action(AIRequestKind.TEMPLATE_GENERATE).run(
        context=OrgContext(organization_id=organization_id),
        payload={"prompt": prompt},
        requested_by_id=requested_by_id,
    )


def draft_marketing(
    *, organization_id: UUID, goal: str, requested_by_id: UUID | None = None
) -> AIRequest:
    if not (goal or "").strip():
        raise ValidationError("Describe the campaign goal.")
    return get_action(AIRequestKind.MARKETING_DRAFT).run(
        context=OrgContext(organization_id=organization_id),
        payload={"goal": goal},
        requested_by_id=requested_by_id,
    )


@transaction.atomic
def create_template_from_ai_request(
    *, request_id: UUID, organization_id: UUID, accepted_by_id: UUID
):
    ai_request = (
        AIRequest.objects.select_for_update()
        .filter(id=request_id, organization_id=organization_id, kind=AIRequestKind.TEMPLATE_GENERATE)
        .first()
    )
    if ai_request is None:
        raise NotFound("Template draft not found.")
    out = ai_request.output_json
    template = create_template(
        CreateTemplateCommand(
            organization_id=organization_id,
            name=out.get("name", "Generated template"),
            schema={"sections": out.get("sections", [])},
        )
    )
    ai_request.accepted = True
    ai_request.accepted_by_id = accepted_by_id
    ai_request.accepted_at = timezone.now()
    ai_request.save(update_fields=["accepted", "accepted_by", "accepted_at", "updated_at"])
    return template
