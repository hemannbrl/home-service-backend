"""Reusable model base classes.

Every domain model builds on these so UUID primary keys and audit timestamps are
consistent platform-wide. UUID keys keep object identifiers non-sequential, which
matters for tenant safety and public-facing references.
"""
import uuid

from django.db import models


class UUIDModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class BaseModel(UUIDModel, TimestampedModel):
    """UUID primary key + created/updated timestamps."""

    class Meta:
        abstract = True
