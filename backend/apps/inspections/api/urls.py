from django.urls import path

from .views import (
    InspectionAgreementView,
    InspectionApproveView,
    InspectionAssignView,
    InspectionCancelView,
    InspectionDetailView,
    InspectionListView,
    InspectionPublishView,
    InspectionReopenView,
    InspectionResponseView,
    InspectionReviewView,
    InspectionScheduleView,
    InspectionSendView,
    InspectionSubmitView,
)

app_name = "inspections"

_p = "<uuid:organization_id>/inspections"

urlpatterns = [
    path(f"{_p}/", InspectionListView.as_view(), name="list"),
    path(f"{_p}/<uuid:inspection_id>/", InspectionDetailView.as_view(), name="detail"),
    path(f"{_p}/<uuid:inspection_id>/responses/", InspectionResponseView.as_view(), name="response"),
    path(f"{_p}/<uuid:inspection_id>/assign/", InspectionAssignView.as_view(), name="assign"),
    path(f"{_p}/<uuid:inspection_id>/schedule/", InspectionScheduleView.as_view(), name="schedule"),
    path(f"{_p}/<uuid:inspection_id>/agreement/", InspectionAgreementView.as_view(), name="agreement"),
    path(f"{_p}/<uuid:inspection_id>/submit/", InspectionSubmitView.as_view(), name="submit"),
    path(f"{_p}/<uuid:inspection_id>/review/", InspectionReviewView.as_view(), name="review"),
    path(f"{_p}/<uuid:inspection_id>/approve/", InspectionApproveView.as_view(), name="approve"),
    path(f"{_p}/<uuid:inspection_id>/publish/", InspectionPublishView.as_view(), name="publish"),
    path(f"{_p}/<uuid:inspection_id>/send/", InspectionSendView.as_view(), name="send"),
    path(f"{_p}/<uuid:inspection_id>/cancel/", InspectionCancelView.as_view(), name="cancel"),
    path(f"{_p}/<uuid:inspection_id>/reopen/", InspectionReopenView.as_view(), name="reopen"),
]
