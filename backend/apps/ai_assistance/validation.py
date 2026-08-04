"""Validate AI output before it is shown to a user.

Guards against the two failure modes that matter: a malformed shape, and the
assistant referencing a finding that does not belong to this inspection (a proxy
for "inventing" findings).
"""
from __future__ import annotations

from shared.exceptions import ValidationError


def validate_executive_summary(data: dict, *, valid_finding_ids: set[str]) -> dict:
    if not isinstance(data, dict) or not isinstance(data.get("summary"), str) or not data["summary"].strip():
        raise ValidationError("AI output missing a valid summary.")

    cleaned_priorities = []
    for item in data.get("priority_findings", []) or []:
        fid = str(item.get("finding_id", ""))
        if fid not in valid_finding_ids:
            # Drop references the model invented rather than surfacing them.
            continue
        cleaned_priorities.append(
            {
                "finding_id": fid,
                "customer_explanation": str(item.get("customer_explanation", "")),
                "recommended_action": str(item.get("recommended_action", "")),
            }
        )

    return {"summary": data["summary"].strip(), "priority_findings": cleaned_priorities}


_SEVERITIES = {"info", "low", "medium", "high", "critical"}
_URGENCIES = {"routine", "soon", "urgent", "immediate"}


def validate_finding_draft(data: dict) -> dict:
    """Coerce a finding-draft output into a safe, storable shape.

    A missing/invalid severity or urgency is clamped to the safest low option
    rather than trusted — the inspector confirms the draft anyway, and we never
    want an invented "critical".
    """
    title = str(data.get("title", "")).strip()
    if not title:
        raise ValidationError("AI finding draft missing a title.")
    severity = data.get("severity")
    urgency = data.get("estimated_urgency")
    return {
        "title": title,
        "category": str(data.get("category", "")).strip(),
        "description": str(data.get("description", "")).strip(),
        "severity": severity if severity in _SEVERITIES else "low",
        "estimated_urgency": urgency if urgency in _URGENCIES else "routine",
        "recommended_action": str(data.get("recommended_action", "")).strip(),
    }


def validate_rewrite(data: dict) -> dict:
    title = str(data.get("title", "")).strip()
    if not title:
        raise ValidationError("AI rewrite missing a title.")
    return {"title": title, "recommended_action": str(data.get("recommended_action", "")).strip()}


def validate_quote_suggestion(
    data: dict, *, valid_finding_ids: set[str], valid_skus: set[str]
) -> dict:
    """Keep only line items that reference a real finding and a real catalog SKU;
    drop anything the model invented, and clamp quantity to a positive number."""
    cleaned = []
    for item in data.get("line_items", []) or []:
        fid = str(item.get("finding_id", ""))
        sku = str(item.get("catalog_sku", ""))
        if fid not in valid_finding_ids or sku not in valid_skus:
            continue
        try:
            qty = float(item.get("quantity", 1) or 1)
        except (TypeError, ValueError):
            qty = 1.0
        cleaned.append(
            {
                "finding_id": fid,
                "catalog_sku": sku,
                "quantity": max(qty, 1.0),
                "description": str(item.get("description", "")).strip(),
            }
        )
    return {"line_items": cleaned}


def validate_report_answer(data: dict) -> dict:
    answer = data.get("answer")
    if not isinstance(answer, str) or not answer.strip():
        raise ValidationError("AI answer missing.")
    return {"answer": answer.strip()}


def validate_homeowner_narrative(data: dict) -> dict:
    narrative = data.get("narrative")
    if not isinstance(narrative, str) or not narrative.strip():
        raise ValidationError("AI narrative missing.")
    urgent = [str(x).strip() for x in (data.get("whats_urgent") or []) if str(x).strip()]
    return {"narrative": narrative.strip(), "whats_urgent": urgent}
