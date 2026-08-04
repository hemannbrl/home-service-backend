"""OpenAI-backed provider using structured (JSON schema) output."""
from __future__ import annotations

import json

from django.conf import settings

from .base import AIProvider, AIResult


class OpenAIProvider(AIProvider):
    def _model_for(self, tier: str) -> str:
        # "strong" gets the higher-quality model for prose/reasoning; everything
        # else falls back to the cheap/fast default.
        if tier == "strong":
            return getattr(settings, "OPENAI_MODEL_STRONG", None) or settings.OPENAI_MODEL
        return getattr(settings, "OPENAI_MODEL_FAST", None) or settings.OPENAI_MODEL

    def generate_json(
        self, *, system: str, prompt: str, schema: dict, tier: str = "fast"
    ) -> AIResult:
        from openai import OpenAI

        model = self._model_for(tier)
        # HSI-17: bound the external call so a hung provider can't block forever.
        client = OpenAI(
            api_key=settings.OPENAI_API_KEY,
            timeout=getattr(settings, "OPENAI_TIMEOUT_SECONDS", 30),
            max_retries=1,
        )
        response = client.chat.completions.create(
            model=model,
            temperature=0.2,
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "assistant_output", "schema": schema, "strict": False},
            },
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        )
        content = response.choices[0].message.content or "{}"
        usage = response.usage
        return AIResult(
            data=json.loads(content),
            model=model,
            prompt_tokens=getattr(usage, "prompt_tokens", 0),
            completion_tokens=getattr(usage, "completion_tokens", 0),
        )

    def embed(self, texts: list[str]) -> list[list[float]]:
        from openai import OpenAI

        if not texts:
            return []
        client = OpenAI(
            api_key=settings.OPENAI_API_KEY,
            timeout=getattr(settings, "OPENAI_TIMEOUT_SECONDS", 30),
            max_retries=1,
        )
        model = getattr(settings, "OPENAI_EMBED_MODEL", "text-embedding-3-small")
        resp = client.embeddings.create(model=model, input=texts)
        return [d.embedding for d in resp.data]

    def analyze_image(
        self, *, system: str, prompt: str, schema: dict, image_b64: str, tier: str = "fast"
    ) -> AIResult:
        from openai import OpenAI

        model = self._model_for(tier)  # gpt-4o / gpt-4o-mini both accept image input
        client = OpenAI(
            api_key=settings.OPENAI_API_KEY,
            timeout=getattr(settings, "OPENAI_TIMEOUT_SECONDS", 30),
            max_retries=1,
        )
        response = client.chat.completions.create(
            model=model,
            temperature=0.2,
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "assistant_output", "schema": schema, "strict": False},
            },
            messages=[
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"},
                        },
                    ],
                },
            ],
        )
        content = response.choices[0].message.content or "{}"
        usage = response.usage
        return AIResult(
            data=json.loads(content),
            model=model,
            prompt_tokens=getattr(usage, "prompt_tokens", 0),
            completion_tokens=getattr(usage, "completion_tokens", 0),
        )
