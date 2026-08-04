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

    def embed(self, texts: list[str]) -> list[list[float]]:
        # Deterministic pseudo-embeddings so retrieval runs offline. Not semantically
        # meaningful, but stable and shaped like real vectors.
        import hashlib

        def vec(t: str) -> list[float]:
            digest = hashlib.sha256(t.encode()).digest()
            return [b / 255.0 for b in digest[:16]]

        return [vec(t) for t in texts]

    def analyze_image(
        self, *, system: str, prompt: str, schema: dict, image_b64: str, tier: str = "fast"
    ) -> AIResult:
        # The image is ignored; produce a plausible schema-shaped result so the
        # whole vision flow (capture → draft → confirm) works offline.
        return AIResult(
            data=_shape_from_schema(schema, prompt),
            model=f"fake-vision-{tier}",
            prompt_tokens=10,
            completion_tokens=20,
        )


def _shape_from_schema(schema: dict, prompt: str) -> dict:
    """Build a plausible object that satisfies ``schema`` (recursively), so the whole
    workflow can be exercised offline. Arrays get one shaped element; enum strings
    pick the first allowed value; objects recurse into their properties."""
    return _default_for("root", schema)


def _default_for(key: str, spec: dict):
    spec_type = spec.get("type")
    if spec_type == "string":
        enum = spec.get("enum")
        return enum[0] if enum else f"Draft {key} generated from the provided facts for review."
    if spec_type == "array":
        return [_default_for(key, spec.get("items", {}))]
    if spec_type == "object":
        return {k: _default_for(k, s) for k, s in spec.get("properties", {}).items()}
    if spec_type in ("integer", "number"):
        return 1
    if spec_type == "boolean":
        return False
    return None
