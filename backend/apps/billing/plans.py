"""Built-in plan definitions and defaults.

These seed the Plan table (via ``sync_plans``) and define the fallback limits used
when an organization has no subscription yet (trial).
"""
from __future__ import annotations

from decimal import Decimal

STARTER = "starter"
PROFESSIONAL = "professional"
BUSINESS = "business"

PLAN_DEFINITIONS = [
    {
        "code": STARTER,
        "name": "Starter",
        "price": Decimal("0.00"),
        "max_users": 3,
        "max_inspections_per_month": 50,
        "features": ["standard_templates", "pdf_reports"],
    },
    {
        "code": PROFESSIONAL,
        "name": "Professional",
        "price": Decimal("99.00"),
        "max_users": 15,
        "max_inspections_per_month": 500,
        "features": ["standard_templates", "pdf_reports", "custom_templates", "ai_summaries", "customer_portal"],
    },
    {
        "code": BUSINESS,
        "name": "Business",
        "price": Decimal("299.00"),
        "max_users": 100,
        "max_inspections_per_month": 5000,
        "features": [
            "standard_templates", "pdf_reports", "custom_templates", "ai_summaries",
            "customer_portal", "api_access", "advanced_roles", "white_labeling",
        ],
    },
]

# Applied when an organization has no Subscription row yet.
TRIAL_LIMITS = {
    "max_users": 3,
    "max_inspections_per_month": 50,
    "features": ["standard_templates", "pdf_reports"],
}


def sync_plans():
    """Create or update the built-in plans. Safe to run repeatedly."""
    from .models import Plan

    for definition in PLAN_DEFINITIONS:
        Plan.objects.update_or_create(
            code=definition["code"],
            defaults={
                "name": definition["name"],
                "price": definition["price"],
                "max_users": definition["max_users"],
                "max_inspections_per_month": definition["max_inspections_per_month"],
                "features": definition["features"],
            },
        )
