"""Central permission catalog and default role → permission mapping.

Authorization is expressed through permission codes, never role names. Roles are
just named bundles of these codes, which lets an organization define custom roles
later without any code changes to permission checks.
"""
from __future__ import annotations

# --- Permission codes -------------------------------------------------------
# Grouped by domain. Add codes here as domains land; keep the string stable once
# shipped since roles reference them.

PERMISSIONS: dict[str, str] = {
    # Organization / membership management
    "member.view": "View members and roles",
    "member.invite": "Invite and manage members",
    "member.manage_roles": "Change member roles",
    "organization.manage": "Edit organization settings and branding",
    "billing.manage": "Manage subscription and billing",
    # Templates
    "template.manage": "Create and edit inspection templates",
    "template.view": "View inspection templates",
    # Inspections
    "inspection.create": "Create inspections",
    "inspection.assign": "Assign inspectors",
    "inspection.complete": "Complete inspections",
    "inspection.review": "Review submitted inspections",
    "inspection.publish": "Publish inspections and reports",
    "inspection.view": "View inspections",
    "inspection.view_all": "View all inspections in the organization",
    # Reports
    "report.view_all": "View all reports",
    # Customers / properties
    "customer.manage": "Create and edit customers and properties",
    "customer.view": "View customers and properties",
    # Quotes
    "quote.manage": "Create and edit quotes",
}


def is_valid_permission(code: str) -> bool:
    return code in PERMISSIONS


# --- System roles -----------------------------------------------------------

OWNER = "owner"
ADMINISTRATOR = "administrator"
MANAGER = "manager"
INSPECTOR = "inspector"
REVIEWER = "reviewer"
OFFICE_STAFF = "office_staff"
READ_ONLY = "read_only"

_ALL = set(PERMISSIONS)

# Default permission bundles per system role. Owner/Administrator get everything;
# the rest are scoped to their job.
DEFAULT_ROLE_PERMISSIONS: dict[str, set[str]] = {
    OWNER: set(_ALL),
    ADMINISTRATOR: set(_ALL),
    MANAGER: {
        "member.view",
        "member.invite",
        "template.manage",
        "template.view",
        "inspection.create",
        "inspection.assign",
        "inspection.complete",
        "inspection.review",
        "inspection.publish",
        "inspection.view",
        "inspection.view_all",
        "report.view_all",
        "customer.manage",
        "customer.view",
        "quote.manage",
    },
    REVIEWER: {
        "template.view",
        "inspection.review",
        "inspection.publish",
        "inspection.view",
        "inspection.view_all",
        "report.view_all",
        "customer.view",
    },
    INSPECTOR: {
        "template.view",
        "inspection.complete",
        "inspection.view",
        "customer.view",
    },
    OFFICE_STAFF: {
        "member.view",
        "inspection.create",
        "inspection.assign",
        "inspection.view",
        "inspection.view_all",
        "customer.manage",
        "customer.view",
        "quote.manage",
        "report.view_all",
    },
    READ_ONLY: {
        "inspection.view",
        "customer.view",
        "template.view",
    },
}

SYSTEM_ROLE_LABELS: dict[str, str] = {
    OWNER: "Owner",
    ADMINISTRATOR: "Administrator",
    MANAGER: "Manager",
    INSPECTOR: "Inspector",
    REVIEWER: "Reviewer",
    OFFICE_STAFF: "Office Staff",
    READ_ONLY: "Read Only",
}
