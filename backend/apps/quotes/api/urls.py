from django.urls import path

from .views import (
    CatalogItemViewSet,
    QuoteDetailView,
    QuoteLineItemDetailView,
    QuoteLineItemsView,
    QuoteListView,
    QuoteSendView,
)

app_name = "quotes"

catalog_list = CatalogItemViewSet.as_view({"get": "list", "post": "create"})
catalog_detail = CatalogItemViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)

_o = "<uuid:organization_id>"

urlpatterns = [
    path(f"{_o}/catalog-items/", catalog_list, name="catalog-list"),
    path(f"{_o}/catalog-items/<uuid:pk>/", catalog_detail, name="catalog-detail"),
    path(f"{_o}/quotes/", QuoteListView.as_view(), name="quote-list"),
    path(f"{_o}/quotes/<uuid:quote_id>/", QuoteDetailView.as_view(), name="quote-detail"),
    path(f"{_o}/quotes/<uuid:quote_id>/line-items/", QuoteLineItemsView.as_view(), name="quote-line-items"),
    path(
        f"{_o}/quotes/<uuid:quote_id>/line-items/<uuid:line_item_id>/",
        QuoteLineItemDetailView.as_view(),
        name="quote-line-item-detail",
    ),
    path(f"{_o}/quotes/<uuid:quote_id>/send/", QuoteSendView.as_view(), name="quote-send"),
]
