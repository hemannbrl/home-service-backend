"""Permanently delete an organization and all of its tenant-owned data.

Tenant tables use PROTECT foreign keys to the organization, so we delete children
in dependency order inside one transaction, then the organization itself (which
CASCADE-deletes memberships, roles, subscription, usage, outbox, audit, sequences).
"""
from __future__ import annotations

from uuid import UUID

from django.db import transaction

from shared.exceptions import NotFound

from ..models import Membership, Organization, Role


@transaction.atomic
def delete_organization(*, organization_id: UUID) -> None:
    org = Organization.objects.filter(id=organization_id).first()
    if org is None:
        raise NotFound("Organization not found.")

    from apps.ai_assistance.models import AIRequest
    from apps.customers.models import Customer
    from apps.findings.models import Finding
    from apps.inspection_templates.models import InspectionTemplate
    from apps.inspections.models import Inspection
    from apps.media.models import MediaAsset
    from apps.properties.models import Property
    from apps.quotes.models import CatalogItem, Quote
    from apps.reports.models import Report

    # Order matters: rows that PROTECT their parents must go first.
    Report.objects.filter(organization=org).delete()
    AIRequest.objects.filter(organization=org).delete()
    MediaAsset.objects.filter(organization=org).delete()
    Finding.objects.filter(organization=org).delete()
    Inspection.objects.filter(organization=org).delete()      # cascades responses
    Quote.objects.filter(organization=org).delete()            # cascades line items
    CatalogItem.objects.filter(organization=org).delete()
    InspectionTemplate.objects.filter(organization=org).delete()  # cascades versions
    Property.objects.filter(organization=org).delete()
    Customer.objects.filter(organization=org).delete()

    # Memberships PROTECT their Role, so remove memberships before roles.
    Membership.objects.filter(organization=org).delete()
    Role.objects.filter(organization=org).delete()

    org.delete()  # CASCADE: subscription, usage, outbox, notifications, audit, sequences
