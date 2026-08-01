from django.urls import path

from .views import ApiTokensView, WebhooksView

app_name = "api_access"

urlpatterns = [
    path("<uuid:organization_id>/api-tokens/", ApiTokensView.as_view(), name="tokens"),
    path("<uuid:organization_id>/webhooks/", WebhooksView.as_view(), name="webhooks"),
]
