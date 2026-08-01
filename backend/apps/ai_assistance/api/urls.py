from django.urls import path

from .views import AcceptAIRequestView, GenerateSummaryView

app_name = "ai_assistance"

urlpatterns = [
    path(
        "<uuid:organization_id>/inspections/<uuid:inspection_id>/ai/summary/",
        GenerateSummaryView.as_view(),
        name="generate-summary",
    ),
    path(
        "<uuid:organization_id>/ai/requests/<uuid:request_id>/accept/",
        AcceptAIRequestView.as_view(),
        name="accept-request",
    ),
]
