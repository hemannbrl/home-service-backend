"""The AIAction framework.

Every AI capability in the product is an ``AIAction``: it declares its contract
(kind, prompt, output schema, model tier, trust policy) and how to build its
prompt and validate its output. The engine (``AIAction.run``) does everything
else once — the provider call, input hashing (for caching/audit), latency and
cost accounting, output validation, and persisting an ``AIRequest``.

Adding a new AI touchpoint = subclass + register. The runtime is shared, so trust
and audit behave identically everywhere.
"""
from __future__ import annotations

import abc
import hashlib
import time
from uuid import UUID

from django.db import transaction

from ..cost import estimate_cost_cents
from ..models import AIRequest
from ..providers import get_provider


class ModelTier:
    FAST = "fast"      # cheap/low-latency: capture, rewrite, parse
    STRONG = "strong"  # higher quality: prose, reasoning, Q&A


class TrustPolicy:
    APPROVE = "approve"    # a draft; a human must accept before it is authoritative
    SUGGEST = "suggest"    # a draft carrying confidence/provenance; still needs accept
    READONLY = "readonly"  # informational only (e.g. homeowner Q&A); never mutates domain data


class AIAction(abc.ABC):
    kind: str                    # must equal an AIRequestKind value
    prompt_version: str
    system: str                  # guardrails / boundaries for the model
    schema: dict                 # JSON Schema for the output
    tier: str = ModelTier.FAST
    trust: str = TrustPolicy.APPROVE
    audience: str = "inspector"  # "inspector" | "homeowner"
    multimodal: bool = False     # if True, run() sends payload["image_b64"] to the provider

    @abc.abstractmethod
    def build_prompt(self, context, payload: dict) -> str:
        """Serialize the grounding facts (+ per-call ``payload``) into the prompt."""

    @abc.abstractmethod
    def validate(self, data: dict, context) -> dict:
        """Reject/repair the model output; returns the cleaned object to store."""

    def run(
        self,
        *,
        context,
        payload: dict | None = None,
        requested_by_id: UUID | None = None,
        client_key: str = "",
    ) -> AIRequest:
        # Gate every AI call on the org's kill switch + monthly budget.
        from ..budget import enforce_budget

        enforce_budget(context.organization_id)

        payload = payload or {}
        prompt = self.build_prompt(context, payload)
        # For image actions, fold the image into the hash so retries with the same
        # photo dedupe but a different photo doesn't.
        hash_material = self.prompt_version + "\n" + prompt
        if self.multimodal:
            hash_material += "\n" + hashlib.sha256(
                (payload.get("image_b64") or "").encode()
            ).hexdigest()
        input_hash = hashlib.sha256(hash_material.encode()).hexdigest()

        # External call — deliberately outside any DB transaction (HSI-17).
        provider = get_provider()
        started = time.monotonic()
        if self.multimodal:
            result = provider.analyze_image(
                system=self.system, prompt=prompt, schema=self.schema,
                image_b64=payload.get("image_b64", ""), tier=self.tier,
            )
        else:
            result = provider.generate_json(
                system=self.system, prompt=prompt, schema=self.schema, tier=self.tier
            )
        latency_ms = int((time.monotonic() - started) * 1000)

        cleaned = self.validate(result.data, context)

        with transaction.atomic():
            return AIRequest.objects.create(
                organization_id=context.organization_id,
                inspection=getattr(context, "inspection", None),
                requested_by_id=requested_by_id,
                kind=self.kind,
                client_key=client_key,
                model_name=result.model,
                prompt_version=self.prompt_version,
                input_hash=input_hash,
                output_json=cleaned,
                prompt_tokens=result.prompt_tokens,
                completion_tokens=result.completion_tokens,
                latency_ms=latency_ms,
                cost_cents=estimate_cost_cents(
                    result.model, result.prompt_tokens, result.completion_tokens
                ),
            )
