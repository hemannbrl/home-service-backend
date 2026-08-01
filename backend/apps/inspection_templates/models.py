from django.db import models

from shared.models import BaseModel


class TemplateStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    ACTIVE = "active", "Active"
    ARCHIVED = "archived", "Archived"


class VersionStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PUBLISHED = "published", "Published"


class InspectionTemplate(BaseModel):
    """A reusable inspection definition owned by an organization."""

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="templates",
    )
    name = models.CharField(max_length=255)
    industry = models.CharField(max_length=64, blank=True)
    status = models.CharField(
        max_length=16, choices=TemplateStatus.choices, default=TemplateStatus.DRAFT
    )

    class Meta:
        ordering = ["name"]
        indexes = [models.Index(fields=["organization", "status"])]

    def __str__(self):
        return self.name


class TemplateVersion(BaseModel):
    """One immutable-once-published version of a template's schema.

    An inspection always references the exact version used at creation time, so a
    later template edit never changes historical inspections.
    """

    template = models.ForeignKey(
        InspectionTemplate, on_delete=models.CASCADE, related_name="versions"
    )
    version_number = models.PositiveIntegerField()
    status = models.CharField(
        max_length=16, choices=VersionStatus.choices, default=VersionStatus.DRAFT
    )
    schema = models.JSONField(default=dict)
    notes = models.CharField(max_length=500, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-version_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["template", "version_number"],
                name="uniq_version_number_per_template",
            )
        ]

    def __str__(self):
        return f"{self.template.name} v{self.version_number}"

    @property
    def is_published(self) -> bool:
        return self.status == VersionStatus.PUBLISHED
