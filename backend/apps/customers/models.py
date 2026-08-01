from django.contrib.postgres.indexes import GinIndex
from django.db import models

from shared.models import BaseModel


class ContactMethod(models.TextChoices):
    EMAIL = "email", "Email"
    PHONE = "phone", "Phone"
    SMS = "sms", "SMS"


class Customer(BaseModel):
    """The property owner, tenant, or client receiving the inspection."""

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="customers",
    )
    name = models.CharField(max_length=255)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    preferred_contact_method = models.CharField(
        max_length=16, choices=ContactMethod.choices, default=ContactMethod.EMAIL
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["organization", "name"]),
            models.Index(fields=["organization", "email"]),
            GinIndex(name="customer_name_trgm", fields=["name"], opclasses=["gin_trgm_ops"]),
        ]

    def __str__(self):
        return self.name


class IntakeStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    COMPLETED = "completed", "Completed"
    EXPIRED = "expired", "Expired"


class IntakeRequest(BaseModel):
    """A request sent to a homeowner to self-fill their details.

    The homeowner opens a public link (no account), submits their contact and
    property info, and that creates the Customer + Property in the inspector's
    organization automatically.
    """

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="intake_requests"
    )
    recipient_email = models.EmailField()
    message = models.TextField(blank=True)
    token_hash = models.CharField(max_length=64, blank=True, db_index=True)
    status = models.CharField(max_length=16, choices=IntakeStatus.choices, default=IntakeStatus.PENDING)
    expires_at = models.DateTimeField(null=True, blank=True)
    # SCHED-2: time the homeowner proposed when booking, for the inspector to confirm.
    preferred_at = models.DateTimeField(null=True, blank=True)
    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.SET_NULL, null=True, blank=True, related_name="intake_requests"
    )
    property = models.ForeignKey(
        "properties.Property", on_delete=models.SET_NULL, null=True, blank=True, related_name="intake_requests"
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Intake for {self.recipient_email} ({self.status})"
