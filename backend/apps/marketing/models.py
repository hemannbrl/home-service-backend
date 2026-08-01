from django.db import models

from shared.models import BaseModel


class Campaign(BaseModel):
    """GROW-7: a one-off marketing email blast to a customer segment."""

    ALL = "all"
    PAST = "past_customers"
    NO_REVIEW = "no_review"
    SEGMENTS = [(ALL, "All customers"), (PAST, "Past customers"), (NO_REVIEW, "Customers without a review")]

    organization = models.ForeignKey("organizations.Organization", on_delete=models.CASCADE, related_name="campaigns")
    segment = models.CharField(max_length=32, default=ALL)
    subject = models.CharField(max_length=255)
    body = models.TextField()
    recipient_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
