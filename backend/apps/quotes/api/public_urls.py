from django.urls import path

from .public_views import PublicQuoteRespondView, PublicQuoteView

app_name = "public_quotes"

urlpatterns = [
    path("quotes/<str:token>/", PublicQuoteView.as_view(), name="detail"),
    path("quotes/<str:token>/respond/", PublicQuoteRespondView.as_view(), name="respond"),
]
