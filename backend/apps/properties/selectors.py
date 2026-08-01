"""Read-side queries for properties."""
from __future__ import annotations

from django.db.models import Q, QuerySet

from .models import Property


def search_properties(*, organization, query: str | None = None) -> QuerySet[Property]:
    qs = Property.objects.filter(organization=organization).select_related("customer")
    if query:
        query = query.strip()
        qs = qs.filter(
            Q(address_line1__icontains=query)
            | Q(city__icontains=query)
            | Q(postal_code__icontains=query)
            | Q(customer__name__icontains=query)
        )
    return qs
