"""OpenAI-backed provider using structured (JSON schema) output."""
from __future__ import annotations

import json

from django.conf import settings

from .base import AIProvider, AIResult


class OpenAIProvider(AIProvider):
    def __init__(self):
        self.model = settings.OPENAI_MODEL

    def generate_json(self, *, system: str, prompt: str, schema: dict) -> AIResult:
        from openai import OpenAI

        # HSI-17: bound the external call so a hung provider can't block forever.
        client = OpenAI(
            api_key=settings.OPENAI_API_KEY,
            timeout=getattr(settings, "OPENAI_TIMEOUT_SECONDS", 30),
            max_retries=1,
        )
        response = client.chat.completions.create(
            model=self.model,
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
            model=self.model,
            prompt_tokens=getattr(usage, "prompt_tokens", 0),
            completion_tokens=getattr(usage, "completion_tokens", 0),
        )
