from django.urls import path

from .views import InvoicesView

app_name = "invoicing"

urlpatterns = [
    path("<uuid:organization_id>/invoices/", InvoicesView.as_view(), name="list"),
]
