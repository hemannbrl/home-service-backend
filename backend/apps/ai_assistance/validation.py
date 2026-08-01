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
