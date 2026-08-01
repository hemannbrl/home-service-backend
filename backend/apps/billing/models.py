from decimal import Decimal

from django.db import models

from shared.models import BaseModel


class Plan(BaseModel):
    """A subscription plan. Limits are enforced server-side, never in the UI only."""

    code = models.SlugField(max_length=32, unique=True)
    name = models.CharField(max_length=64)
    price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    interval = models.CharField(max_length=16, default="month")
    max_users = models.PositiveIntegerField(default=3)
    max_inspections_per_month = models.PositiveIntegerField(default=50)
    features = models.JSONField(default=list, blank=True)
    stripe_price_id = models.CharField(max_length=64, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["price"]

    def __str__(self):
        return self.name

    def has_feature(self, feature: str) -> bool:
        return feature in (self.features or [])


class SubscriptionStatus(models.TextChoices):
    TRIALING = "trialing", "Trialing"
    ACTIVE = "active", "Active"
    PAST_DUE = "past_due", "Past Due"
    CANCELED = "canceled", "Canceled"


class Subscription(BaseModel):
    organization = models.OneToOneField(
        "organizations.Organization", on_delete=models.CASCADE, related_name="subscription"
    )
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    status = models.CharField(
        max_length=16, choices=SubscriptionStatus.choices, default=SubscriptionStatus.TRIALING
    )
    stripe_customer_id = models.CharField(max_length=64, blank=True)
    stripe_subscription_id = models.CharField(max_length=64, blank=True)
    current_period_end = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.organization_id} / {self.plan.code}"

    @property
    def is_current(self) -> bool:
        return self.status in (SubscriptionStatus.TRIALING, SubscriptionStatus.ACTIVE)


class UsageRecord(BaseModel):
    """Per-organization usage counter for a metric within a period (YYYY-MM)."""

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="usage_records"
    )
    metric = models.CharField(max_length=32)
    period = models.CharField(max_length=7)  # e.g. "2026-07"
    count = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "metric", "period"], name="uniq_usage_per_period"
            )
        ]

    def __str__(self):
        return f"{self.metric} {self.period}: {self.count}"


class WebhookEvent(BaseModel):
    """Idempotency + audit record for inbound Stripe webhooks."""

    stripe_event_id = models.CharField(max_length=64, unique=True)
    event_type = models.CharField(max_length=64)
    payload = models.JSONField(default=dict)
    processed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.event_type} ({self.stripe_event_id})"
