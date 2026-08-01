"""API-layer helpers: mapping domain exceptions to HTTP responses."""
from __future__ import annotations

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from shared import exceptions as domain

_STATUS_MAP = {
    domain.ValidationError: status.HTTP_400_BAD_REQUEST,
    domain.PermissionDenied: status.HTTP_403_FORBIDDEN,
    domain.NotFound: status.HTTP_404_NOT_FOUND,
    domain.ConflictError: status.HTTP_409_CONFLICT,
    domain.InvalidTransition: status.HTTP_409_CONFLICT,
    domain.EntitlementError: status.HTTP_402_PAYMENT_REQUIRED,
    domain.DomainError: status.HTTP_400_BAD_REQUEST,
}


def custom_exception_handler(exc, context):
    """Translate domain errors, then fall back to DRF's default handling."""
    for exc_type, http_status in _STATUS_MAP.items():
        if isinstance(exc, exc_type):
            return Response({"detail": exc.message}, status=http_status)
    return drf_exception_handler(exc, context)
