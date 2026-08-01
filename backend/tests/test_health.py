"""HSI-34: health check probes the database and Redis."""
import pytest
from django.test import Client

pytestmark = pytest.mark.django_db


def test_health_ok_when_redis_up(monkeypatch):
    import redis

    class FakeRedis:
        def ping(self):
            return True

    monkeypatch.setattr(redis, "from_url", lambda *a, **k: FakeRedis())
    resp = Client().get("/health/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["checks"]["database"] == "ok"
    assert body["checks"]["redis"] == "ok"


def test_health_degraded_when_redis_down(monkeypatch):
    import redis

    def boom(*a, **k):
        raise ConnectionError("redis down")

    monkeypatch.setattr(redis, "from_url", boom)
    resp = Client().get("/health/")
    assert resp.status_code == 503
    assert resp.json()["checks"]["redis"] == "error"
