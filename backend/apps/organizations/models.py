from django.conf import settings
from django.db import models

from shared.models import BaseModel

from .enums import MembershipStatus, SubscriptionStatus, TradeType


class Organization(BaseModel):
    """A paying company — the tenant boundary for the whole platform."""

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=80, unique=True)
    trade_type = models.CharField(
        max_length=32, choices=TradeType.choices, default=TradeType.OTHER
    )
    timezone = models.CharField(max_length=64, default="UTC")
    default_currency = models.CharField(max_length=3, default="USD")
    subscription_status = models.CharField(
        max_length=16,
        choices=SubscriptionStatus.choices,
        default=SubscriptionStatus.TRIALING,
    )
    branding_settings = models.JSONField(default=dict, blank=True)
    report_settings = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Role(BaseModel):
    """A named bundle of permission codes within an organization.

    System roles are seeded on organization creation. Organizations may add their
    own custom roles later; permission checks only ever inspect the code set.
    """

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="roles"
    )
    slug = models.SlugField(max_length=64)
    name = models.CharField(max_length=64)
    permissions = models.JSONField(default=list, blank=True)
    is_system = models.BooleanField(default=False)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "slug"], name="uniq_role_slug_per_org"
            )
        ]

    def __str__(self):
        return f"{self.name} ({self.organization_id})"

    def has_permission(self, code: str) -> bool:
        return code in set(self.permissions or [])


class Membership(BaseModel):
    """Associates a user with an organization and a role."""

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="memberships"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships"
    )
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="memberships")
    status = models.CharField(
        max_length=16, choices=MembershipStatus.choices, default=MembershipStatus.ACTIVE
    )
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sent_invitations",
    )
    joined_at = models.DateTimeField(null=True, blank=True)

    # HSI-14: invitation acceptance. Only the hash of the invite token is stored.
    invite_token_hash = models.CharField(max_length=64, blank=True, db_index=True)
    invite_expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "user"], name="uniq_membership_per_user_org"
            )
        ]

    def __str__(self):
        return f"{self.user_id} @ {self.organization_id}"

    @property
    def is_active(self) -> bool:
        return self.status == MembershipStatus.ACTIVE

    def has_permission(self, code: str) -> bool:
        return self.is_active and self.role.has_permission(code)


class OrgSequence(models.Model):
    """Per-organization monotonic counter (HSI-11).

    Used to allocate gap-tolerant sequential numbers (inspection references, quote
    numbers) without racing: the row is locked with ``select_for_update`` while it
    is incremented, so concurrent creates get distinct values instead of colliding
    on a unique constraint.
    """

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="sequences"
    )
    key = models.CharField(max_length=64)
    value = models.PositiveBigIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "key"], name="uniq_org_sequence_key"
            )
        ]

    def __str__(self):
        return f"{self.organization_id}:{self.key}={self.value}"
