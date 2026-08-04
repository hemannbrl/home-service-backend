from django.urls import path

from .public_views import (
    PublicRepairItemsView,
    PublicReportAskView,
    PublicReportCommentView,
    PublicReportConfirmView,
    PublicReportView,
    public_report_media,
    public_report_pdf,
)

app_name = "public_reports"

urlpatterns = [
    path("reports/<str:token>/", PublicReportView.as_view(), name="detail"),
    path("reports/<str:token>/pdf/", public_report_pdf, name="pdf"),
    path("reports/<str:token>/media/<uuid:asset_id>/", public_report_media, name="media"),
    path("reports/<str:token>/confirm/", PublicReportConfirmView.as_view(), name="confirm"),
    path("reports/<str:token>/comments/", PublicReportCommentView.as_view(), name="comment"),
    path("reports/<str:token>/ask/", PublicReportAskView.as_view(), name="ask"),
    path("reports/<str:token>/repair-items/", PublicRepairItemsView.as_view(), name="repair-items"),
    path("reports/<str:token>/repair-items/<uuid:item_id>/", PublicRepairItemsView.as_view(), name="repair-item"),
]
