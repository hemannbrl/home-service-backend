from django.urls import path

from .public_views import PublicAgreementView

app_name = "public_inspections"

urlpatterns = [
    path("agreements/<str:token>/", PublicAgreementView.as_view(), name="agreement"),
]
