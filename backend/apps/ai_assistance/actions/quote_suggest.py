"""Revenue-bridge actions: suggest quote line items from findings, and draft a
homeowner-friendly narrative of the report.

The quote action maps findings to catalog services and quantities only — prices
always come from the catalog when the quote is built, never from the model.
"""
from __future__ import annotations

from ..models import AIRequestKind
from ..prompts import (
    HOMEOWNER_NARRATIVE_PROMPT_VERSION,
    HOMEOWNER_NARRATIVE_SCHEMA,
    QUOTE_SUGGEST_PROMPT_VERSION,
    QUOTE_SUGGEST_SCHEMA,
    SYSTEM_BOUNDARIES,
    build_inspection_facts,
    build_quote_suggest_prompt,
)
from ..validation import validate_homeowner_narrative, validate_quote_suggestion
from .base import AIAction, ModelTier, TrustPolicy


class QuoteSuggestAction(AIAction):
    kind = AIRequestKind.QUOTE_SUGGEST
    prompt_version = QUOTE_SUGGEST_PROMPT_VERSION
    system = SYSTEM_BOUNDARIES
    schema = QUOTE_SUGGEST_SCHEMA
    tier = ModelTier.FAST
    trust = TrustPolicy.APPROVE
    audience = "inspector"

    def build_prompt(self, context, payload: dict) -> str:
        return build_quote_suggest_prompt(context)

    def validate(self, data: dict, context) -> dict:
        return validate_quote_suggestion(
            data,
            valid_finding_ids=context.valid_finding_ids,
            valid_skus={c.sku for c in context.catalog if c.sku},
        )


class HomeownerNarrativeAction(AIAction):
    kind = AIRequestKind.HOMEOWNER_NARRATIVE
    prompt_version = HOMEOWNER_NARRATIVE_PROMPT_VERSION
    system = SYSTEM_BOUNDARIES
    schema = HOMEOWNER_NARRATIVE_SCHEMA
    tier = ModelTier.STRONG          # customer-facing prose
    trust = TrustPolicy.APPROVE
    audience = "homeowner"

    def build_prompt(self, context, payload: dict) -> str:
        return (
            "Write a warm, plain-language summary of this inspection for the "
            "homeowner (no jargon), and list what is most urgent. Use only these "
            "facts.\n\n" + build_inspection_facts(context.inspection)
        )

    def validate(self, data: dict, context) -> dict:
        return validate_homeowner_narrative(data)
