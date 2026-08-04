"""Top-of-funnel actions: parse an intake request, generate an inspection
template, and draft a marketing campaign. All org-scoped (no inspection)."""
from __future__ import annotations

from ..models import AIRequestKind
from ..prompts import (
    INTAKE_PARSE_PROMPT_VERSION,
    INTAKE_SCHEMA,
    INTAKE_SYSTEM,
    MARKETING_DRAFT_PROMPT_VERSION,
    MARKETING_SCHEMA,
    MARKETING_SYSTEM,
    TEMPLATE_GENERATE_PROMPT_VERSION,
    TEMPLATE_SCHEMA,
    TEMPLATE_SYSTEM,
    build_intake_prompt,
    build_marketing_prompt,
    build_template_prompt,
)
from ..validation import validate_intake, validate_marketing, validate_template
from .base import AIAction, ModelTier, TrustPolicy


class IntakeParseAction(AIAction):
    kind = AIRequestKind.INTAKE_PARSE
    prompt_version = INTAKE_PARSE_PROMPT_VERSION
    system = INTAKE_SYSTEM
    schema = INTAKE_SCHEMA
    tier = ModelTier.FAST
    trust = TrustPolicy.APPROVE
    audience = "inspector"

    def build_prompt(self, context, payload: dict) -> str:
        return build_intake_prompt(payload.get("text", ""))

    def validate(self, data: dict, context) -> dict:
        return validate_intake(data)


class TemplateGenerateAction(AIAction):
    kind = AIRequestKind.TEMPLATE_GENERATE
    prompt_version = TEMPLATE_GENERATE_PROMPT_VERSION
    system = TEMPLATE_SYSTEM
    schema = TEMPLATE_SCHEMA
    tier = ModelTier.STRONG
    trust = TrustPolicy.APPROVE
    audience = "inspector"

    def build_prompt(self, context, payload: dict) -> str:
        return build_template_prompt(payload.get("prompt", ""))

    def validate(self, data: dict, context) -> dict:
        return validate_template(data)


class MarketingDraftAction(AIAction):
    kind = AIRequestKind.MARKETING_DRAFT
    prompt_version = MARKETING_DRAFT_PROMPT_VERSION
    system = MARKETING_SYSTEM
    schema = MARKETING_SCHEMA
    tier = ModelTier.FAST
    trust = TrustPolicy.APPROVE
    audience = "inspector"

    def build_prompt(self, context, payload: dict) -> str:
        return build_marketing_prompt(payload.get("goal", ""))

    def validate(self, data: dict, context) -> dict:
        return validate_marketing(data)
