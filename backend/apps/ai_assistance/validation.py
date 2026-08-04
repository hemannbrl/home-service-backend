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


def validate_intake(data: dict) -> dict:
    fields = ["name", "email", "phone", "address", "preferred_time", "notes"]
    return {f: str(data.get(f, "") or "").strip() for f in fields}


_FIELD_TYPES = {"text", "boolean", "number", "photo", "select"}


def validate_template(data: dict) -> dict:
    """Coerce a generated template into the schema ``create_template`` expects,
    generating unique slug keys and clamping unknown field types to text."""
    from django.utils.text import slugify

    name = str(data.get("name", "")).strip() or "Generated template"
    sections = []
    used_section_keys: set[str] = set()
    for si, sec in enumerate(data.get("sections", []) or []):
        title = str(sec.get("title", "")).strip()
        if not title:
            continue
        skey = _unique(slugify(title) or f"section-{si}", used_section_keys)
        fields = []
        used_field_keys: set[str] = set()
        for fi, fld in enumerate(sec.get("fields", []) or []):
            label = str(fld.get("label", "")).strip()
            if not label:
                continue
            fkey = _unique(slugify(label) or f"field-{fi}", used_field_keys)
            ftype = fld.get("type")
            fields.append(
                {"key": fkey, "label": label, "type": ftype if ftype in _FIELD_TYPES else "text"}
            )
        if fields:
            sections.append({"key": skey, "title": title, "fields": fields})
    if not sections:
        raise ValidationError("Generated template had no usable sections.")
    return {"name": name, "sections": sections}


def _unique(base: str, used: set[str]) -> str:
    key, n = base, 1
    while key in used:
        n += 1
        key = f"{base}-{n}"
    used.add(key)
    return key


def validate_marketing(data: dict) -> dict:
    subject = str(data.get("subject", "")).strip()
    body = str(data.get("body", "")).strip()
    if not subject or not body:
        raise ValidationError("AI campaign draft incomplete.")
    return {"subject": subject, "body": body}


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
