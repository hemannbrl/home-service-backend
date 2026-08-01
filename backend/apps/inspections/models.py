from django.conf import settings
from django.db import models

from shared.models import BaseModel

from .enums import InspectionStatus, Severity


class Inspection(BaseModel):
    """One inspection event.

    References the exact template version used at creation time so later template
    edits never mutate historical inspections.
    """

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT, related_name="inspections"
    )
    property = models.ForeignKey(
        "properties.Property", on_delete=models.PROTECT, related_name="inspections"
    )
    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.PROTECT, related_name="inspections"
    )
    template_version = models.ForeignKey(
        "inspection_templates.TemplateVersion", on_delete=models.PROTECT, related_name="inspections"
    )
    reference = models.CharField(max_length=32, blank=True)

    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_inspections",
    )
    status = models.CharField(
        max_length=16, choices=InspectionStatus.choices, default=InspectionStatus.DRAFT
    )

    scheduled_at = models.DateTimeField(null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(default=60)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)

    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="completed_inspections",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="reviewed_inspections",
    )

    internal_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "assigned_to"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "reference"], name="uniq_inspection_reference_per_org"
            )
        ]

    def __str__(self):
        return self.reference or str(self.id)


class InspectionResponse(BaseModel):
    """The answer to a single template field for one inspection."""

    inspection = models.ForeignKey(
        Inspection, on_delete=models.CASCADE, related_name="responses"
    )
    field_key = models.CharField(max_length=64)
    value_type = models.CharField(max_length=16)
    value_json = models.JSONField(null=True, blank=True)
    severity = models.CharField(
        max_length=16, choices=Severity.choices, blank=True, default=""
    )
    recommendation = models.TextField(blank=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "field_key"]
        constraints = [
            models.UniqueConstraint(
                fields=["inspection", "field_key"], name="uniq_response_per_field"
            )
        ]

    def __str__(self):
        return f"{self.inspection_id}:{self.field_key}"


class InspectionAgreement(BaseModel):
    """PAY-3: a pre-inspection service agreement the homeowner e-signs via a public
    link. The body is snapshotted at creation; the signature captures typed name,
    time, and IP for a defensible record."""

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="agreements"
    )
    inspection = models.OneToOneField(
        Inspection, on_delete=models.CASCADE, related_name="agreement"
    )
    body = models.TextField()
    token_hash = models.CharField(max_length=64, blank=True, db_index=True)
    signer_name = models.CharField(max_length=255, blank=True)
    signer_ip = models.GenericIPAddressField(null=True, blank=True)
    signed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_signed(self) -> bool:
        return self.signed_at is not None
