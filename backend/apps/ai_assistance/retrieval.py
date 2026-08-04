"""Embedding-based retrieval for grounding.

For a single report's findings (tens of items), ranking in memory is more than
enough — no vector database needed. This embeds the question and each finding,
ranks by cosine similarity, and returns the top matches; if the provider has no
embeddings, it falls back to the first K so Q&A still works.
"""
from __future__ import annotations

import math

from .providers import get_provider

# Only bother ranking when a report has more findings than we'd send anyway.
RETRIEVAL_K = 8


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def rank_findings_by_question(findings: list, question: str, k: int = RETRIEVAL_K) -> list:
    if len(findings) <= k or not (question or "").strip():
        return findings
    texts = [f"{f.title}. {f.recommended_action or ''}" for f in findings]
    try:
        vectors = get_provider().embed([question, *texts])
    except NotImplementedError:
        return findings[:k]
    query_vec, finding_vecs = vectors[0], vectors[1:]
    ranked = sorted(
        zip(findings, finding_vecs, strict=False),
        key=lambda pair: _cosine(query_vec, pair[1]),
        reverse=True,
    )
    return [f for f, _ in ranked[:k]]
