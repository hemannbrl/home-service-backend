from django.urls import path

from .views import (
    AcceptAIRequestView,
    ConfirmFindingDraftView,
    ConfirmQuoteSuggestionView,
    DraftFindingView,
    GenerateSummaryView,
    HomeownerNarrativeView,
    RewriteFindingView,
    SuggestQuoteView,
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
        "<uuid:organization_id>/inspections/<uuid:inspection_id>/ai/suggest-quote/",
        SuggestQuoteView.as_view(),
        name="suggest-quote",
    ),
    path(
        "<uuid:organization_id>/ai/requests/<uuid:request_id>/confirm-quote/",
        ConfirmQuoteSuggestionView.as_view(),
        name="confirm-quote",
    ),
    path(
        "<uuid:organization_id>/inspections/<uuid:inspection_id>/ai/homeowner-narrative/",
        HomeownerNarrativeView.as_view(),
        name="homeowner-narrative",
    ),
]
