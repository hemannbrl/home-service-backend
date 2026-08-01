from decimal import Decimal

from django.db import models

from shared.models import BaseModel

MONEY = dict(max_digits=12, decimal_places=2)


class CatalogItem(BaseModel):
    """A reusable priced service/product an organization can quote."""

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT, related_name="catalog_items"
    )
    name = models.CharField(max_length=255)
    sku = models.CharField(max_length=64, blank=True)
    unit = models.CharField(max_length=32, default="each")
    unit_price = models.DecimalField(**MONEY, default=Decimal("0.00"))
    # Optional mapping so a finding category can suggest this service.
    finding_category = models.CharField(max_length=120, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        indexes = [models.Index(fields=["organization", "finding_category"])]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(unit_price__gte=0), name="catalog_unit_price_nonneg"
            )
        ]

    def __str__(self):
        return self.name


class QuoteStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    SENT = "sent", "Sent"
    APPROVED = "approved", "Approved"
    DECLINED = "declined", "Declined"
    EXPIRED = "expired", "Expired"


class Quote(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT, related_name="quotes"
    )
    inspection = models.ForeignKey(
        "inspections.Inspection", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="quotes",
    )
    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.PROTECT, related_name="quotes"
    )
    number = models.CharField(max_length=32)
    status = models.CharField(max_length=16, choices=QuoteStatus.choices, default=QuoteStatus.DRAFT)
    currency = models.CharField(max_length=3, default="USD")

    subtotal = models.DecimalField(**MONEY, default=Decimal("0.00"))
    tax_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal("0.0000"))
    tax_amount = models.DecimalField(**MONEY, default=Decimal("0.00"))
    total = models.DecimalField(**MONEY, default=Decimal("0.00"))

    notes = models.TextField(blank=True)
    valid_until = models.DateField(null=True, blank=True)

    public_token_hash = models.CharField(max_length=64, blank=True, db_index=True)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "number"], name="uniq_quote_number_per_org"
            ),
            models.CheckConstraint(condition=models.Q(total__gte=0), name="quote_total_nonneg"),
            # BUG-10: at most one quote auto-created per inspection (race backstop).
            models.UniqueConstraint(
                fields=["inspection"], condition=models.Q(inspection__isnull=False),
                name="uniq_quote_per_inspection",
            ),
        ]

    def __str__(self):
        return self.number


class QuoteLineItem(BaseModel):
    quote = models.ForeignKey(Quote, on_delete=models.CASCADE, related_name="line_items")
    finding = models.ForeignKey(
        "findings.Finding", on_delete=models.SET_NULL, null=True, blank=True, related_name="quote_lines"
    )
    catalog_item = models.ForeignKey(
        CatalogItem, on_delete=models.SET_NULL, null=True, blank=True, related_name="quote_lines"
    )
    description = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("1.00"))
    unit_price = models.DecimalField(**MONEY, default=Decimal("0.00"))
    line_total = models.DecimalField(**MONEY, default=Decimal("0.00"))
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "created_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gte=0), name="line_qty_nonneg"),
            models.CheckConstraint(condition=models.Q(unit_price__gte=0), name="line_unit_price_nonneg"),
        ]

    def __str__(self):
        return self.description
