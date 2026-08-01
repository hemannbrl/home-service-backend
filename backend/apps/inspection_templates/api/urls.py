from django.urls import path

from .views import (
    StarterTemplateListView,
    TemplateDetailView,
    TemplateListView,
    TemplateNewVersionView,
    TemplateVersionDetailView,
    TemplateVersionPublishView,
    UseStarterTemplateView,
)

app_name = "inspection_templates"

urlpatterns = [
    path("<uuid:organization_id>/starter-templates/", StarterTemplateListView.as_view(), name="starter-list"),
    path("<uuid:organization_id>/starter-templates/<str:key>/use/", UseStarterTemplateView.as_view(), name="starter-use"),
    path("<uuid:organization_id>/templates/", TemplateListView.as_view(), name="template-list"),
    path(
        "<uuid:organization_id>/templates/<uuid:template_id>/",
        TemplateDetailView.as_view(),
        name="template-detail",
    ),
    path(
        "<uuid:organization_id>/templates/<uuid:template_id>/new-version/",
        TemplateNewVersionView.as_view(),
        name="template-new-version",
    ),
    path(
        "<uuid:organization_id>/template-versions/<uuid:version_id>/",
        TemplateVersionDetailView.as_view(),
        name="version-detail",
    ),
    path(
        "<uuid:organization_id>/template-versions/<uuid:version_id>/publish/",
        TemplateVersionPublishView.as_view(),
        name="version-publish",
    ),
]
