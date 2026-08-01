"""Base domain exceptions.

Domain/service code raises these; the API layer maps them to HTTP responses so
views stay thin and business rules stay framework-agnostic.
"""
from __future__ import annotations


class DomainError(Exception):
    """Base class for all business-rule violations."""

    default_message = "A domain error occurred."

    def __init__(self, message: str | None = None):
        super().__init__(message or self.default_message)
        self.message = message or self.default_message


class ValidationError(DomainError):
    default_message = "The provided data is invalid."


class PermissionDenied(DomainError):
    default_message = "You do not have permission to perform this action."


class NotFound(DomainError):
    default_message = "The requested resource was not found."


class ConflictError(DomainError):
    default_message = "The request conflicts with the current state."


class InvalidTransition(DomainError):
    """Raised when a state machine is asked for an illegal transition."""

    default_message = "This state transition is not allowed."


class EntitlementError(DomainError):
    """Raised when an action exceeds the organization's plan limits."""

    default_message = "Your plan does not allow this action."
