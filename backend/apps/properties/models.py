from django.contrib.postgres.indexes import GinIndex
from django.db import models

from shared.models import BaseModel


class PropertyType(models.TextChoices):
    SINGLE_FAMILY = "single_family", "Single Family"
    MULTI_FAMILY = "multi_family", "Multi Family"
    CONDO = "condo", "Condo"
    COMMERCIAL = "commercial", "Commercial"
    INDUSTRIAL = "industrial", "Industrial"
    OTHER = "other", "Other"


class Property(BaseModel):
    """A physical inspection location, owned by a customer within a tenant."""

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="properties",
    )
    customer = models.ForeignKey(
        "customers.Customer",
        on_delete=models.PROTECT,
        related_name="properties",
    )
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=120, blank=True)
    state = models.CharField(max_length=120, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    country = models.CharField(max_length=2, default="US")
    property_type = models.CharField(
        max_length=20, choices=PropertyType.choices, default=PropertyType.SINGLE_FAMILY
    )
    year_built = models.PositiveIntegerField(null=True, blank=True)
    # Optional industry-specific data. Core queryable fields stay normalized above.
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["address_line1"]
        verbose_name_plural = "properties"
        indexes = [
            models.Index(fields=["organization", "customer"]),
            GinIndex(name="property_address_trgm", fields=["address_line1"], opclasses=["gin_trgm_ops"]),
        ]

    def __str__(self):
        return self.address_line1

    @property
    def full_address(self) -> str:
        parts = [self.address_line1, self.address_line2, self.city, self.state, self.postal_code]
        return ", ".join(p for p in parts if p)
