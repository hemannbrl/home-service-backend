"""AI provider interface.

AI is an assistive subsystem: given a prompt and an expected JSON shape, a provider
returns structured data plus token usage. Domain code never calls a vendor SDK
directly — it goes through this interface so providers are swappable and testable.
"""
from __future__ import annotations

import abc
from dataclasses import dataclass


@dataclass(frozen=True)
class AIResult:
    data: dict
    model: str
    prompt_tokens: int
    completion_tokens: int


class AIProvider(abc.ABC):
    @abc.abstractmethod
    def generate_json(
        self, *, system: str, prompt: str, schema: dict, tier: str = "fast"
    ) -> AIResult:
        """Return a JSON object conforming to ``schema`` (JSON Schema).

        ``tier`` selects a model class ("fast" for cheap/low-latency drafting,
        "strong" for higher-quality prose/reasoning). Providers map it to a
        concrete model; a provider that has only one model may ignore it.
        """
        ...

    def analyze_image(
        self, *, system: str, prompt: str, schema: dict, image_b64: str, tier: str = "fast"
    ) -> AIResult:
        """Vision variant: return JSON conforming to ``schema``, grounded in a
        base64-encoded image plus the prompt. Providers without vision may leave
        the default, which signals the capability is unavailable."""
        raise NotImplementedError("This provider does not support image analysis.")

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one embedding vector per input text. Used to rank a report's
        findings by relevance to a question. Providers without embeddings may
        leave the default; callers fall back to no ranking."""
        raise NotImplementedError("This provider does not support embeddings.")
