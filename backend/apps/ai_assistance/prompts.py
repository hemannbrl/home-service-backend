"""Prompt construction and output schemas.

Prompts are built only from inspection facts already captured by a human. The
system prompt sets hard boundaries: the assistant rewrites and summarises, it does
not invent findings, set prices, certify safety, or make compliance claims. Prompt
strings are versioned so audit records can be tied to the exact instructions used.
"""
from __future__ import annotations

SUMMARY_PROMPT_VERSION = "summary-v1"

SYSTEM_BOUNDARIES = (
    "You are an assistant that drafts clear, customer-friendly inspection report "
    "content for a home-service company. Strict rules: only use the facts provided; "
    "never invent findings, measurements, prices, or defects; do not make binding "
    "safety certifications or legal/compliance claims; do not recommend anything not "
    "supported by the findings. Everything you produce is a draft for a human "
    "reviewer to edit and approve."
)

EXECUTIVE_SUMMARY_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "priority_findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "finding_id": {"type": "string"},
                    "customer_explanation": {"type": "string"},
                    "recommended_action": {"type": "string"},
                },
                "required": ["finding_id", "customer_explanation"],
            },
        },
    },
    "required": ["summary"],
}


SEVERITIES = ["info", "low", "medium", "high", "critical"]
URGENCIES = ["routine", "soon", "urgent", "immediate"]

# --- Finding from a field note (voice-transcribed or typed) ------------------
FINDING_FROM_NOTE_PROMPT_VERSION = "finding-note-v1"

FINDING_DRAFT_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "category": {"type": "string"},
        "description": {"type": "string"},
        "severity": {"type": "string", "enum": SEVERITIES},
        "estimated_urgency": {"type": "string", "enum": URGENCIES},
        "recommended_action": {"type": "string"},
    },
    "required": ["title", "severity"],
}


def build_finding_note_prompt(inspection, note: str) -> str:
    """Turn a raw field note into the facts+instruction body for a finding draft."""
    return (
        f"Property: {inspection.property.full_address}\n"
        f"Inspector's raw note (transcribed from voice or typed on-site):\n"
        f'"""{note.strip()}"""\n\n'
        "Structure this single observation into one finding. Do not add defects the "
        "note doesn't mention. Choose severity from "
        f"{SEVERITIES} and estimated_urgency from {URGENCIES} based only on what the "
        "note says; if unclear, pick the lower option. Write a concise professional "
        "title and a recommended_action a homeowner can act on."
    )


# --- Rewrite a rough finding into clean, consistent language -----------------
REWRITE_FINDING_PROMPT_VERSION = "rewrite-finding-v1"

REWRITE_FINDING_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "recommended_action": {"type": "string"},
    },
    "required": ["title"],
}


def build_rewrite_finding_prompt(title: str, note: str) -> str:
    return (
        "Rewrite this inspector's finding into clear, professional, customer-facing "
        "language. Keep the same meaning and severity — do not add new defects or "
        "recommendations.\n"
        f"Title: {title.strip()}\n"
        f"Notes: {note.strip() or '-'}"
    )


# --- Suggest quote line items from findings ---------------------------------
QUOTE_SUGGEST_PROMPT_VERSION = "quote-suggest-v1"

QUOTE_SUGGEST_SCHEMA = {
    "type": "object",
    "properties": {
        "line_items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "finding_id": {"type": "string"},
                    "catalog_sku": {"type": "string"},
                    "quantity": {"type": "number"},
                    "description": {"type": "string"},
                },
                "required": ["finding_id", "catalog_sku"],
            },
        }
    },
    "required": ["line_items"],
}


def build_quote_suggest_prompt(context) -> str:
    """Ask the model to map findings to catalog services. It never sets prices —
    it only picks a catalog SKU and a quantity; the real price comes from the
    catalog when the quote is built."""
    lines = ["Findings that may need follow-up work (id | severity | category | title):"]
    for f in context.findings:
        lines.append(f"- {f.id} | {f.severity} | {f.category or '-'} | {f.title}")
    lines.append("")
    lines.append("Available catalog services (sku | name | maps-to finding category):")
    for c in context.catalog:
        lines.append(f"- {c.sku or '(no sku)'} | {c.name} | {c.finding_category or '-'}")
    lines.append("")
    lines.append(
        "For each finding that warrants paid repair work, pick the single best "
        "matching catalog service by sku and a sensible quantity (default 1). Only "
        "reference finding ids and catalog skus listed above — never invent either, "
        "and do not set prices. Skip informational findings that need no work."
    )
    return "\n".join(lines)


# --- Homeowner report Q&A ---------------------------------------------------
REPORT_QA_PROMPT_VERSION = "report-qa-v1"

REPORT_QA_SYSTEM = (
    "You answer a homeowner's question about their home-inspection report. Use ONLY "
    "the findings provided below. If the report doesn't contain the answer, say you "
    "don't have that information and suggest they contact their inspector. Never "
    "invent defects, give a safety certification, quote a price, or offer advice not "
    "grounded in the findings. Plain, reassuring language."
)

REPORT_QA_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string"}},
    "required": ["answer"],
}


def build_report_qa_prompt(context, question: str) -> str:
    lines = [f"Property: {context.inspection.property.full_address}" if context.inspection else ""]
    lines.append("Inspection findings (severity | title | recommended action):")
    for f in context.findings:
        lines.append(f"- {f.severity} | {f.title} | {f.recommended_action or '-'}")
    if not context.findings:
        lines.append("- (no findings recorded)")
    lines.append("")
    lines.append(f"Homeowner's question: {question.strip()}")
    return "\n".join(lines)


# --- Homeowner-friendly report narrative ------------------------------------
HOMEOWNER_NARRATIVE_PROMPT_VERSION = "homeowner-narrative-v1"

HOMEOWNER_NARRATIVE_SCHEMA = {
    "type": "object",
    "properties": {
        "narrative": {"type": "string"},
        "whats_urgent": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["narrative"],
}


# --- Parse a freeform intake request ----------------------------------------
INTAKE_PARSE_PROMPT_VERSION = "intake-parse-v1"
INTAKE_SYSTEM = (
    "Extract structured contact and booking details from a homeowner's message. "
    "Only use what is stated — leave a field empty if it isn't mentioned, and never "
    "invent contact information."
)
INTAKE_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "email": {"type": "string"},
        "phone": {"type": "string"},
        "address": {"type": "string"},
        "preferred_time": {"type": "string"},
        "notes": {"type": "string"},
    },
}


def build_intake_prompt(text: str) -> str:
    return f'Homeowner message:\n"""{text.strip()}"""'


# --- Generate an inspection template ----------------------------------------
TEMPLATE_GENERATE_PROMPT_VERSION = "template-generate-v1"
TEMPLATE_FIELD_TYPES = ["text", "boolean", "number", "photo", "select"]
TEMPLATE_SYSTEM = (
    "You design home-inspection checklist templates. Produce clear sections and "
    "fields appropriate to the requested inspection type. Each field type must be one "
    f"of {TEMPLATE_FIELD_TYPES}."
)
TEMPLATE_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "sections": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "fields": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "label": {"type": "string"},
                                "type": {"type": "string", "enum": TEMPLATE_FIELD_TYPES},
                            },
                            "required": ["label", "type"],
                        },
                    },
                },
                "required": ["title", "fields"],
            },
        },
    },
    "required": ["name", "sections"],
}


def build_template_prompt(prompt: str) -> str:
    return (
        f"Design an inspection template for: {prompt.strip()}\n"
        "Use 3–6 sections with a few relevant fields each."
    )


# --- Draft a marketing campaign ---------------------------------------------
MARKETING_DRAFT_PROMPT_VERSION = "marketing-draft-v1"
MARKETING_SYSTEM = (
    "You draft short, friendly marketing emails for a home-service company. Keep it "
    "concise and honest — no spammy claims or guarantees."
)
MARKETING_SCHEMA = {
    "type": "object",
    "properties": {"subject": {"type": "string"}, "body": {"type": "string"}},
    "required": ["subject", "body"],
}


def build_marketing_prompt(goal: str) -> str:
    return f"Draft a campaign email for this goal: {goal.strip()}"


def build_inspection_facts(inspection) -> str:
    """Serialize the human-entered facts of an inspection into a prompt body."""
    lines: list[str] = []
    lines.append(f"Inspection reference: {inspection.reference}")
    lines.append(f"Property: {inspection.property.full_address}")
    lines.append(f"Customer: {inspection.customer.name}")
    lines.append("")

    findings = list(inspection.findings.all())
    if findings:
        lines.append("Findings (id | severity | title | description | recommended action):")
        for f in findings:
            lines.append(
                f"- {f.id} | {f.severity} | {f.title} | {f.description or '-'} | "
                f"{f.recommended_action or '-'}"
            )
    else:
        lines.append("Findings: none recorded.")

    responses = list(inspection.responses.all())
    notable = [
        r for r in responses if r.value_json not in (None, "", [], {}) and r.severity
    ]
    if notable:
        lines.append("")
        lines.append("Notable responses (field | value | severity):")
        for r in notable:
            lines.append(f"- {r.field_key} | {r.value_json} | {r.severity}")

    return "\n".join(lines)
