from django.db import models

from apps.inspections.enums import FindingStatus, Severity, Urgency
from shared.models import BaseModel


class Finding(BaseModel):
    """A business-significant observation derived from an inspection.

    A finding is more meaningful than a raw checklist answer — it is what drives
    report content and, later, quotes. It carries its own organization reference
    for tenant-scoped queries and reporting.
    """

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT, related_name="findings"
    )
    inspection = models.ForeignKey(
        "inspections.Inspection", on_delete=models.CASCADE, related_name="findings"
    )
    category = models.CharField(max_length=120, blank=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    severity = models.CharField(
        max_length=16, choices=Severity.choices, default=Severity.LOW
    )
    status = models.CharField(
        max_length=16, choices=FindingStatus.choices, default=FindingStatus.OPEN
    )
    recommended_action = models.TextField(blank=True)
    estimated_urgency = models.CharField(
        max_length=16, choices=Urgency.choices, default=Urgency.ROUTINE
    )
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "-severity"]
        indexes = [
            models.Index(fields=["organization", "severity"]),
            models.Index(fields=["inspection"]),
        ]

    def __str__(self):
        return self.title
