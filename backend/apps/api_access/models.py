from django.db import models

from shared.models import BaseModel


class ApiToken(BaseModel):
    """GROW-4: a personal-access token for the public API, scoped to one org.
    Only the SHA-256 hash is stored; the raw token is shown once at creation."""

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="api_tokens"
    )
    name = models.CharField(max_length=120)
    token_hash = models.CharField(max_length=64, db_index=True)
    prefix = models.CharField(max_length=12, blank=True)  # shown in the UI to identify the token
    last_used_at = models.DateTimeField(null=True, blank=True)
    revoked = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]


class Webhook(BaseModel):
    """GROW-4: an outbound webhook. On subscribed events we POST an HMAC-signed
    JSON payload to `url`."""

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="webhooks"
    )
    url = models.URLField(max_length=500)
    secret = models.CharField(max_length=64)
    event_types = models.JSONField(default=list)  # e.g. ["report.published", "quote.approved"]
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]
