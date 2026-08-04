from django.conf import settings
from django.db import models

from shared.models import BaseModel


class AIRequestKind(models.TextChoices):
    EXECUTIVE_SUMMARY = "executive_summary", "Executive summary"
    REWRITE_NOTE = "rewrite_note", "Rewrite note"
    GROUP_FINDINGS = "group_findings", "Group findings"
    FINDING_FROM_NOTE = "finding_from_note", "Finding from note"
    PHOTO_TO_FINDING = "photo_to_finding", "Finding from photo"
    REWRITE_FINDING = "rewrite_finding", "Rewrite finding"
    HOMEOWNER_NARRATIVE = "homeowner_narrative", "Homeowner-friendly narrative"
    REPORT_QA = "report_qa", "Homeowner report Q&A"
    INTAKE_PARSE = "intake_parse", "Parse intake request"
    TEMPLATE_GENERATE = "template_generate", "Generate inspection template"
    MARKETING_DRAFT = "marketing_draft", "Draft marketing campaign"


class AIRequest(BaseModel):
    """Audit record for every AI generation.

    Stores enough to reproduce and account for each output — model, prompt version,
    a hash of the input, the raw output, token usage, and who (if anyone) accepted
    it. AI output is always a draft: nothing here is authoritative until a human
    accepts it.
    """

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT, related_name="ai_requests"
    )
    inspection = models.ForeignKey(
        "inspections.Inspection",
        on_delete=models.CASCADE,
        related_name="ai_requests",
        null=True,
        blank=True,
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="ai_requests",
    )

    kind = models.CharField(max_length=32, choices=AIRequestKind.choices)
    # Client-supplied idempotency key. A field capture made offline is retried from
    # a local queue when signal returns; the same key means "the same capture", so
    # a retry returns the existing draft instead of creating a duplicate.
    client_key = models.CharField(max_length=64, blank=True, db_index=True)
    model_name = models.CharField(max_length=100)
    prompt_version = models.CharField(max_length=32)
    input_hash = models.CharField(max_length=64)
    output_json = models.JSONField(default=dict)
    prompt_tokens = models.PositiveIntegerField(default=0)
    completion_tokens = models.PositiveIntegerField(default=0)
    # Operational + learning signal: how long the provider took, an estimated
    # cost, and whether a human edited the draft before accepting it (a proxy for
    # draft quality that feeds prompt iteration).
    latency_ms = models.PositiveIntegerField(default=0)
    cost_cents = models.PositiveIntegerField(default=0)
    was_edited = models.BooleanField(default=False)

    accepted = models.BooleanField(default=False)
    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="accepted_ai_requests",
    )
    accepted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["organization", "kind"]),
            models.Index(fields=["inspection"]),
        ]

    def __str__(self):
        return f"{self.kind} ({self.model_name})"


class OrgAISettings(BaseModel):
    """Per-organization AI controls: a kill switch and a monthly spend cap.

    Absence of a row means the defaults (enabled, unlimited) — so AI keeps working
    for orgs that never touch these settings.
    """

    organization = models.OneToOneField(
        "organizations.Organization", on_delete=models.CASCADE, related_name="ai_settings"
    )
    enabled = models.BooleanField(default=True)
    # 0 = unlimited. Compared against the sum of this month's AIRequest.cost_cents.
    monthly_budget_cents = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"AI settings for {self.organization_id}"
