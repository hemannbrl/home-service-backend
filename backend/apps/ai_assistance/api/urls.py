from django.urls import path

from .views import (
    AcceptAIRequestView,
    ConfirmFindingDraftView,
    ConfirmTemplateView,
    DraftFindingView,
    DraftMarketingView,
    GenerateSummaryView,
    GenerateTemplateView,
    HomeownerNarrativeView,
    ParseIntakeView,
    PhotoFindingView,
    RewriteFindingView,
)

app_name = "ai_assistance"

urlpatterns = [
    path(
        "<uuid:organization_id>/inspections/<uuid:inspection_id>/ai/summary/",
        GenerateSummaryView.as_view(),
        name="generate-summary",
    ),
    path(
        "<uuid:organization_id>/inspections/<uuid:inspection_id>/ai/finding-draft/",
        DraftFindingView.as_view(),
        name="draft-finding",
    ),
    path(
        "<uuid:organization_id>/inspections/<uuid:inspection_id>/ai/photo-finding/",
        PhotoFindingView.as_view(),
        name="photo-finding",
    ),
    path(
        "<uuid:organization_id>/inspections/<uuid:inspection_id>/ai/rewrite-finding/",
        RewriteFindingView.as_view(),
        name="rewrite-finding",
    ),
    path(
        "<uuid:organization_id>/ai/requests/<uuid:request_id>/accept/",
        AcceptAIRequestView.as_view(),
        name="accept-request",
    ),
    path(
        "<uuid:organization_id>/ai/requests/<uuid:request_id>/confirm-finding/",
        ConfirmFindingDraftView.as_view(),
        name="confirm-finding",
    ),
    path(
        "<uuid:organization_id>/inspections/<uuid:inspection_id>/ai/homeowner-narrative/",
        HomeownerNarrativeView.as_view(),
        name="homeowner-narrative",
    ),
    path(
        "<uuid:organization_id>/ai/parse-intake/",
        ParseIntakeView.as_view(),
        name="parse-intake",
    ),
    path(
        "<uuid:organization_id>/ai/generate-template/",
        GenerateTemplateView.as_view(),
        name="generate-template",
    ),
    path(
        "<uuid:organization_id>/ai/requests/<uuid:request_id>/confirm-template/",
        ConfirmTemplateView.as_view(),
        name="confirm-template",
    ),
    path(
        "<uuid:organization_id>/ai/draft-marketing/",
        DraftMarketingView.as_view(),
        name="draft-marketing",
    ),
]
