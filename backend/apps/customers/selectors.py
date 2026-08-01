"""Read-side queries for customers."""
from __future__ import annotations

from django.db.models import Q, QuerySet

from .models import Customer


def search_customers(*, organization, query: str | None = None) -> QuerySet[Customer]:
    qs = Customer.objects.filter(organization=organization)
    if query:
        query = query.strip()
        qs = qs.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query)
        )
    return qs
