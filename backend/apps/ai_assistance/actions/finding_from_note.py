"""Field-capture actions: turn a raw note into a structured finding, and rewrite
a rough finding into clean customer-facing language.

The client handles voice→text (browser speech recognition or Whisper); these
actions take the resulting text. Both are drafts the inspector confirms — nothing
is written to the inspection until they do (see ``create_finding_from_ai_request``).
"""
from __future__ import annotations

from ..models import AIRequestKind
from ..prompts import (
    FINDING_DRAFT_SCHEMA,
    FINDING_FROM_NOTE_PROMPT_VERSION,
    PHOTO_TO_FINDING_PROMPT_VERSION,
    PHOTO_TO_FINDING_SYSTEM,
    REWRITE_FINDING_PROMPT_VERSION,
    REWRITE_FINDING_SCHEMA,
    SYSTEM_BOUNDARIES,
    build_finding_note_prompt,
    build_photo_finding_prompt,
    build_rewrite_finding_prompt,
)
from ..validation import validate_finding_draft, validate_rewrite
from .base import AIAction, ModelTier, TrustPolicy


class FindingFromNoteAction(AIAction):
    kind = AIRequestKind.FINDING_FROM_NOTE
    prompt_version = FINDING_FROM_NOTE_PROMPT_VERSION
    system = SYSTEM_BOUNDARIES
    schema = FINDING_DRAFT_SCHEMA
    tier = ModelTier.FAST           # high-frequency field capture — keep it cheap/fast
    trust = TrustPolicy.SUGGEST
    audience = "inspector"

    def build_prompt(self, context, payload: dict) -> str:
        return build_finding_note_prompt(context.inspection, payload.get("note", ""))

    def validate(self, data: dict, context) -> dict:
        return validate_finding_draft(data)


class PhotoToFindingAction(AIAction):
    kind = AIRequestKind.PHOTO_TO_FINDING
    prompt_version = PHOTO_TO_FINDING_PROMPT_VERSION
    system = PHOTO_TO_FINDING_SYSTEM
    schema = FINDING_DRAFT_SCHEMA   # same finding-draft output as a note
    tier = ModelTier.FAST           # gpt-4o-mini class handles vision at low cost
    trust = TrustPolicy.SUGGEST
    audience = "inspector"
    multimodal = True               # run() sends payload["image_b64"] to the provider

    def build_prompt(self, context, payload: dict) -> str:
        return build_photo_finding_prompt(context.inspection)

    def validate(self, data: dict, context) -> dict:
        return validate_finding_draft(data)


class RewriteFindingAction(AIAction):
    kind = AIRequestKind.REWRITE_FINDING
    prompt_version = REWRITE_FINDING_PROMPT_VERSION
    system = SYSTEM_BOUNDARIES
    schema = REWRITE_FINDING_SCHEMA
    tier = ModelTier.FAST
    trust = TrustPolicy.APPROVE
    audience = "inspector"

    def build_prompt(self, context, payload: dict) -> str:
        return build_rewrite_finding_prompt(payload.get("title", ""), payload.get("note", ""))

    def validate(self, data: dict, context) -> dict:
        return validate_rewrite(data)
