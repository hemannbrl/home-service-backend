"""Shared pytest fixtures."""
import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.organizations.services.create_organization import (
    CreateOrganizationCommand,
    create_organization,
)

User = get_user_model()


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    """Isolate DRF throttle history between tests (it lives in the cache)."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def make_user(db):
    counter = {"n": 0}

    def _make(email=None, password="password123", **kwargs):
        counter["n"] += 1
        email = email or f"user{counter['n']}@example.com"
        kwargs.setdefault("email_verified", True)  # realistic default; override for gating tests
        return User.objects.create_user(email=email, password=password, **kwargs)

    return _make


@pytest.fixture
def make_org(db):
    def _make(owner, name="Acme Roofing", trade_type="roofing"):
        return create_organization(
            CreateOrganizationCommand(
                name=name, owner_id=owner.id, trade_type=trade_type
            )
        )

    return _make
