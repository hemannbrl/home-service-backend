from django.urls import path

from .views import ExtCustomersView, ExtInspectionsView

app_name = "ext"

urlpatterns = [
    path("inspections/", ExtInspectionsView.as_view(), name="inspections"),
    path("customers/", ExtCustomersView.as_view(), name="customers"),
]
