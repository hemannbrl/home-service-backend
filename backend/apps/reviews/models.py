from django.db import models

from shared.models import BaseModel


class Review(BaseModel):
    """GROW-1: a review requested after a job. Created 'pending' with a public
    token; the customer submits a star rating + comment via a link."""

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="reviews"
    )
    inspection = models.ForeignKey(
        "inspections.Inspection", on_delete=models.SET_NULL, null=True, blank=True, related_name="reviews"
    )
    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.SET_NULL, null=True, blank=True, related_name="reviews"
    )
    token_hash = models.CharField(max_length=64, blank=True, db_index=True)
    rating = models.PositiveSmallIntegerField(null=True, blank=True)  # 1-5
    body = models.TextField(blank=True)
    author_name = models.CharField(max_length=255, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_submitted(self) -> bool:
        return self.submitted_at is not None
