"""Deterministic provider for local development and tests.

Produces a plausible, schema-shaped result without any network call, so the whole
AI workflow (generate → validate → store → review) can be exercised offline.
"""
from __future__ import annotations

from .base import AIProvider, AIResult


class FakeProvider(AIProvider):
    def generate_json(
        self, *, system: str, prompt: str, schema: dict, tier: str = "fast"
    ) -> AIResult:
        data = _shape_from_schema(schema, prompt)
        return AIResult(
            data=data,
            model=f"fake-{tier}",
            prompt_tokens=len(prompt.split()),
            completion_tokens=20,
        )


def _shape_from_schema(schema: dict, prompt: str) -> dict:
    """Build a minimal object satisfying the top-level required keys of a schema."""
    result: dict = {}
    props = schema.get("properties", {})
    for key, spec in props.items():
        result[key] = _default_for(key, spec)
    return result


def _default_for(key: str, spec: dict):
    spec_type = spec.get("type")
    if spec_type == "string":
        return f"Draft {key} generated from inspection facts for review."
    if spec_type == "array":
        return []
    if spec_type == "object":
        return {}
    if spec_type in ("integer", "number"):
        return 0
    if spec_type == "boolean":
        return False
    return None
