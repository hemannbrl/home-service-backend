from django.urls import path

from .views import (
    PortalContactView,
    PortalDirectoryView,
    PortalInspectionsView,
    PortalQuoteDetailView,
    PortalQuotesView,
    PortalReportDetailView,
    PortalReportMessagesView,
    PortalReportPdfView,
    PortalReportsView,
    PortalSummaryView,
)

app_name = "portal"

urlpatterns = [
    path("summary/", PortalSummaryView.as_view(), name="summary"),
    path("reports/", PortalReportsView.as_view(), name="reports"),
    path("reports/<uuid:report_id>/", PortalReportDetailView.as_view(), name="report-detail"),
    path("reports/<uuid:report_id>/pdf/", PortalReportPdfView.as_view(), name="report-pdf"),
    path("reports/<uuid:report_id>/messages/", PortalReportMessagesView.as_view(), name="report-messages"),
    path("quotes/", PortalQuotesView.as_view(), name="quotes"),
    path("quotes/<uuid:quote_id>/", PortalQuoteDetailView.as_view(), name="quote-detail"),
    path("quotes/<uuid:quote_id>/respond/", PortalQuoteDetailView.as_view(), name="quote-respond"),
    path("inspections/", PortalInspectionsView.as_view(), name="inspections"),
    path("directory/", PortalDirectoryView.as_view(), name="directory"),
    path("directory/<uuid:org_id>/contact/", PortalContactView.as_view(), name="contact"),
]
