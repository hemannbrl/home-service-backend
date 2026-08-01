"""GROW-7: resolve a customer segment and send a campaign."""
from __future__ import annotations

from uuid import UUID

from django.db import transaction

from shared.events import record_event

from .models import Campaign


def _recipients(organization, segment: str):
    from apps.customers.models import Customer

    qs = Customer.objects.filter(organization=organization).exclude(email="")
    if segment == Campaign.PAST:
        qs = qs.filter(inspections__isnull=False).distinct()
    elif segment == Campaign.NO_REVIEW:
        # Customers with a published report but no submitted review.
        qs = qs.filter(reports__status="published").exclude(reviews__submitted_at__isnull=False).distinct()
    return list(qs.values_list("email", flat=True).distinct())


@transaction.atomic
def run_campaign(*, organization_id: UUID, organization, segment: str, subject: str, body: str) -> Campaign:
    emails = _recipients(organization, segment)
    campaign = Campaign.objects.create(
        organization_id=organization_id, segment=segment, subject=subject.strip()[:255],
        body=body, recipient_count=len(emails),
    )
    for email in emails:
        record_event(
            event_type="marketing.email",
            payload={"recipient_email": email, "subject": campaign.subject, "body": body,
                     "campaign_id": str(campaign.id)},
            organization_id=organization_id,
        )
    return campaign
