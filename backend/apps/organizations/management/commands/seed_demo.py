"""Seed realistic demo data into an organization (for demos / screenshots).

Usage:
    python manage.py seed_demo --org <uuid> [--force]

Creates customers, properties, a catalog, published templates, inspections across
lifecycle states, findings, published reports, and quotes in varied statuses.
Idempotent guard: refuses to run if the org already has customers unless --force.
"""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.customers.models import Customer
from apps.findings.models import Finding
from apps.inspection_templates.services.manage_template import (
    CreateTemplateCommand,
    create_new_version,
    create_template,
    publish_version,
)
from apps.inspection_templates.starter_templates import STARTER_TEMPLATES
from apps.inspections.enums import FindingStatus, InspectionStatus, Severity, Urgency
from apps.inspections.models import Inspection
from apps.organizations.models import Membership, Organization
from apps.properties.models import Property, PropertyType
from apps.quotes.models import CatalogItem, QuoteStatus
from apps.quotes.services.manage_quote import (
    AddLineItemCommand,
    CreateQuoteCommand,
    add_line_item,
    create_quote,
)
from apps.reports.models import Report, ReportStatus

DEFAULT_ORG = "b6e51950-3c11-4a03-8e24-71bd93a71d41"

CUSTOMERS = [
    ("Sarah Whitfield", "sarah.whitfield@example.com", "(415) 555-0142", "123 Maple Avenue", "San Jose", "CA", "95112", 1998),
    ("Marcus Delgado", "marcus.delgado@example.com", "(408) 555-0198", "88 Birchwood Court", "Santa Clara", "CA", "95050", 2005),
    ("Priya Nair", "priya.nair@example.com", "(650) 555-0177", "412 Cedar Lane", "Mountain View", "CA", "94040", 1972),
    ("Tom & Angela Brooks", "brooks.family@example.com", "(510) 555-0110", "27 Oakhurst Drive", "Fremont", "CA", "94536", 2011),
    ("Devon Carter", "devon.carter@example.com", "(925) 555-0163", "9 Sunset Ridge", "Pleasanton", "CA", "94566", 1989),
    ("Lena Petrova", "lena.petrova@example.com", "(415) 555-0125", "301 Harborview Blvd", "San Mateo", "CA", "94401", 2019),
    ("Raymond Okafor", "raymond.okafor@example.com", "(408) 555-0189", "56 Willowbrook Way", "Sunnyvale", "CA", "94086", 1965),
    ("Hannah Kim", "hannah.kim@example.com", "(650) 555-0134", "742 Elmwood Street", "Palo Alto", "CA", "94301", 2002),
]

CATALOG = [
    ("Roof shingle repair (per sq)", "ROOF-REP", "sq", "285.00", "roofing"),
    ("Gutter cleaning & resealing", "GUT-CLN", "job", "220.00", "gutters"),
    ("HVAC tune-up & filter", "HVAC-TUN", "job", "165.00", "hvac"),
    ("Attic insulation top-up", "INS-ATT", "job", "980.00", "insulation"),
    ("Water heater replacement", "WH-REPL", "each", "1450.00", "plumbing"),
    ("Electrical panel upgrade", "ELEC-PNL", "job", "2100.00", "electrical"),
    ("Chimney flashing repair", "CHM-FLS", "job", "540.00", "roofing"),
]

FINDINGS = [
    ("Cracked shingles on south slope", "roofing", Severity.MEDIUM, Urgency.SOON),
    ("Gutter separation at NE corner", "gutters", Severity.LOW, Urgency.ROUTINE),
    ("HVAC filter heavily clogged", "hvac", Severity.MEDIUM, Urgency.SOON),
    ("Water staining in attic decking", "roofing", Severity.HIGH, Urgency.URGENT),
    ("Corroded water heater fitting", "plumbing", Severity.HIGH, Urgency.URGENT),
    ("Undersized electrical panel", "electrical", Severity.CRITICAL, Urgency.IMMEDIATE),
    ("Minor flashing gap at chimney", "roofing", Severity.LOW, Urgency.ROUTINE),
]


class Command(BaseCommand):
    help = "Seed realistic demo data into an organization."

    def add_arguments(self, parser):
        parser.add_argument("--org", default=DEFAULT_ORG)
        parser.add_argument("--force", action="store_true", help="Seed even if data exists.")

    @transaction.atomic
    def handle(self, *args, **opts):
        org_id = opts["org"]
        org = Organization.objects.filter(id=org_id).first()
        if org is None:
            raise CommandError(f"Organization {org_id} not found.")
        if Customer.objects.filter(organization_id=org_id).exists() and not opts["force"]:
            raise CommandError("Org already has customers. Re-run with --force to add more.")

        membership = Membership.objects.filter(organization_id=org_id).select_related("user").first()
        user_id = membership.user_id if membership else None
        now = timezone.now()
        p = self.stdout.write

        # 1. Customers + properties
        customers, properties = [], []
        for name, email, phone, addr, city, state, zip_, year in CUSTOMERS:
            c = Customer.objects.create(
                organization_id=org_id, name=name, email=email, phone=phone,
                notes="Imported demo contact.",
            )
            prop = Property.objects.create(
                organization_id=org_id, customer=c, address_line1=addr, city=city,
                state=state, postal_code=zip_, property_type=PropertyType.SINGLE_FAMILY,
                year_built=year,
            )
            customers.append(c)
            properties.append(prop)
        p(f"  customers/properties: {len(customers)}")

        # 2. Catalog
        for nm, sku, unit, price, cat in CATALOG:
            CatalogItem.objects.create(
                organization_id=org_id, name=nm, sku=sku, unit=unit,
                unit_price=Decimal(price), finding_category=cat,
            )
        p(f"  catalog items: {len(CATALOG)}")

        # 3. Published templates from starters
        versions = []
        for starter in STARTER_TEMPLATES[:3]:
            v = create_template(CreateTemplateCommand(
                organization_id=org_id, name=starter["name"],
                industry=starter.get("industry", ""), schema=starter["schema"],
            ))
            publish_version(version_id=v.id, organization_id=org_id)
            versions.append(v)
        # Leave the first template with an editable draft (v2) alongside its
        # published v1, so a fresh seed always has a template to demo editing.
        if versions:
            create_new_version(template_id=versions[0].template_id, organization_id=org_id)
        p(f"  published templates: {len(versions)} (+1 editable draft)")

        # 4. Inspections across lifecycle states (+ findings + reports for published)
        states = [
            InspectionStatus.PUBLISHED, InspectionStatus.PUBLISHED, InspectionStatus.APPROVED,
            InspectionStatus.UNDER_REVIEW, InspectionStatus.IN_PROGRESS, InspectionStatus.SCHEDULED,
            InspectionStatus.PUBLISHED, InspectionStatus.SUBMITTED, InspectionStatus.SCHEDULED,
            InspectionStatus.PUBLISHED,
        ]
        inspections = []
        for i, status in enumerate(states):
            prop = properties[i % len(properties)]
            ver = versions[i % len(versions)]
            sched = now - timedelta(days=30) + timedelta(days=i * 3)
            insp = Inspection.objects.create(
                organization_id=org_id, property=prop, customer=prop.customer,
                template_version=ver, reference=f"INSP-{900001 + i}",
                assigned_to_id=user_id, status=status,
                scheduled_at=sched, duration_minutes=90,
            )
            terminal = status in (InspectionStatus.PUBLISHED, InspectionStatus.APPROVED)
            if status != InspectionStatus.SCHEDULED:
                insp.started_at = sched
            if terminal or status in (InspectionStatus.SUBMITTED, InspectionStatus.UNDER_REVIEW):
                insp.completed_at = sched + timedelta(hours=2)
                insp.completed_by_id = user_id
            if terminal:
                insp.reviewed_at = sched + timedelta(days=1)
                insp.reviewed_by_id = user_id
            if status == InspectionStatus.PUBLISHED:
                insp.published_at = sched + timedelta(days=1, hours=2)
            insp.save()
            inspections.append(insp)

            # findings on completed inspections
            if terminal or status in (InspectionStatus.SUBMITTED, InspectionStatus.UNDER_REVIEW):
                for j in range(2):
                    title, cat, sev, urg = FINDINGS[(i + j) % len(FINDINGS)]
                    Finding.objects.create(
                        organization_id=org_id, inspection=insp, category=cat, title=title,
                        severity=sev, status=FindingStatus.OPEN, estimated_urgency=urg,
                        display_order=j,
                    )
            # published report
            if status == InspectionStatus.PUBLISHED:
                Report.objects.create(
                    organization_id=org_id, inspection=insp, version=1,
                    status=ReportStatus.PUBLISHED, generated_at=insp.published_at,
                    published_at=insp.published_at,
                    html_snapshot="<h1>Inspection Report</h1><p>Demo report content.</p>",
                    snapshot_data={"reference": insp.reference},
                )
        p(f"  inspections: {len(inspections)} (+ findings + reports)")

        # 5. Quotes in varied statuses
        quote_specs = [
            (QuoteStatus.APPROVED, [("Roof shingle repair (per sq)", 4, "285.00"), ("Chimney flashing repair", 1, "540.00")]),
            (QuoteStatus.SENT, [("HVAC tune-up & filter", 1, "165.00"), ("Attic insulation top-up", 1, "980.00")]),
            (QuoteStatus.DRAFT, [("Gutter cleaning & resealing", 1, "220.00")]),
            (QuoteStatus.APPROVED, [("Water heater replacement", 1, "1450.00")]),
            (QuoteStatus.SENT, [("Electrical panel upgrade", 1, "2100.00"), ("HVAC tune-up & filter", 1, "165.00")]),
            (QuoteStatus.DECLINED, [("Roof shingle repair (per sq)", 6, "285.00")]),
            (QuoteStatus.DRAFT, [("Attic insulation top-up", 1, "980.00")]),
            (QuoteStatus.EXPIRED, [("Gutter cleaning & resealing", 2, "220.00")]),
            (QuoteStatus.SENT, [("Chimney flashing repair", 1, "540.00"), ("Roof shingle repair (per sq)", 3, "285.00")]),
        ]
        for i, (status, lines) in enumerate(quote_specs):
            cust = customers[i % len(customers)]
            q = create_quote(CreateQuoteCommand(
                organization_id=org_id, customer_id=cust.id,
                tax_rate=Decimal("0.0850"), notes="Prepared from inspection findings.",
            ))
            for desc, qty, price in lines:
                add_line_item(AddLineItemCommand(
                    organization_id=org_id, quote_id=q.id, description=desc,
                    quantity=Decimal(qty), unit_price=Decimal(price),
                ))
            q.status = status
            q.valid_until = (now + timedelta(days=21)).date()
            if status == QuoteStatus.APPROVED:
                q.approved_at = now - timedelta(days=i)
            q.save(update_fields=["status", "valid_until", "approved_at", "updated_at"])
        p(f"  quotes: {len(quote_specs)}")

        p(self.style.SUCCESS(f"Seeded demo data into org {org.name} ({org_id})."))
