from django.urls import path

from .views import (
    InspectionMessagesView,
    InspectionReportsView,
    ReportDetailView,
    ReportPublishView,
    ReportReviewView,
    ReportRevokeView,
    ReportShareView,
)

app_name = "reports"

urlpatterns = [
    path(
        "<uuid:organization_id>/inspections/<uuid:inspection_id>/reports/",
        InspectionReportsView.as_view(),
        name="inspection-reports",
    ),
    path(
        "<uuid:organization_id>/inspections/<uuid:inspection_id>/messages/",
        InspectionMessagesView.as_view(),
        name="inspection-messages",
    ),
    path("<uuid:organization_id>/reports/<uuid:report_id>/", ReportDetailView.as_view(), name="detail"),
    path("<uuid:organization_id>/reports/<uuid:report_id>/share/", ReportShareView.as_view(), name="share"),
    path("<uuid:organization_id>/reports/<uuid:report_id>/publish/", ReportPublishView.as_view(), name="publish"),
    path("<uuid:organization_id>/reports/<uuid:report_id>/revoke/", ReportRevokeView.as_view(), name="revoke"),
    path("<uuid:organization_id>/reports/<uuid:report_id>/review/", ReportReviewView.as_view(), name="review"),
]
