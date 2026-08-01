"""Versioned API URL registry.

Each domain app appends its routes here as it lands, keeping a single
discoverable surface for the v1 API.
"""
from django.urls import include, path

from apps.billing.api.views import StripeWebhookView

urlpatterns: list = [
    path("auth/", include("apps.accounts.api.urls")),
    path("billing/webhooks/stripe/", StripeWebhookView.as_view(), name="stripe-webhook"),
    path("organizations/", include("apps.billing.api.urls")),
    path("organizations/", include("apps.organizations.api.urls")),
    path("organizations/", include("apps.customers.api.urls")),
    path("organizations/", include("apps.properties.api.urls")),
    path("organizations/", include("apps.inspection_templates.api.urls")),
    path("organizations/", include("apps.inspections.api.urls")),
    path("organizations/", include("apps.findings.api.urls")),
    path("organizations/", include("apps.media.api.urls")),
    path("organizations/", include("apps.ai_assistance.api.urls")),
    path("organizations/", include("apps.reports.api.urls")),
    path("organizations/", include("apps.quotes.api.urls")),
    path("organizations/", include("apps.notifications.api.urls")),
    path("organizations/", include("apps.analytics.api.urls")),
    path("organizations/", include("apps.api_access.api.urls")),
    path("organizations/", include("apps.reviews.api.urls")),
    path("organizations/", include("apps.service_plans.api.urls")),
    path("organizations/", include("apps.marketing.api.urls")),
    path("organizations/", include("apps.invoicing.api.urls")),
    path("ext/", include("apps.api_access.api.ext_urls")),
    path("organizations/", include("apps.audit.urls")),
    path("portal/", include("apps.portal.api.urls")),
    path("public/", include("apps.reports.api.public_urls")),
    path("public/", include("apps.inspections.api.public_urls")),
    path("public/", include("apps.quotes.api.public_urls")),
    path("public/", include("apps.customers.api.public_urls")),
    path("public/", include("apps.reviews.api.public_urls")),
]
