from django.db import models

from shared.models import BaseModel


class Invoice(BaseModel):
    """PAY-1: a bill to a customer for approved work, paid via Stripe Checkout.
    Separate from the org's SaaS subscription billing."""

    DRAFT = "draft"
    SENT = "sent"
    PAID = "paid"
    STATUSES = [(DRAFT, "Draft"), (SENT, "Sent"), (PAID, "Paid")]

    organization = models.ForeignKey("organizations.Organization", on_delete=models.CASCADE, related_name="invoices")
    customer = models.ForeignKey("customers.Customer", on_delete=models.SET_NULL, null=True, blank=True, related_name="invoices")
    quote = models.ForeignKey("quotes.Quote", on_delete=models.SET_NULL, null=True, blank=True, related_name="invoices")
    number = models.CharField(max_length=32, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    currency = models.CharField(max_length=8, default="usd")
    status = models.CharField(max_length=16, choices=STATUSES, default=DRAFT)
    stripe_session_id = models.CharField(max_length=255, blank=True)
    checkout_url = models.URLField(max_length=1000, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
