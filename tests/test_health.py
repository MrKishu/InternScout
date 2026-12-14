import pytest
from app import create_app
from config import TestConfig
from backend.database import connection


@pytest.fixture
def client():
    return create_app(TestConfig).test_client()


def test_health_without_db_config(client, monkeypatch):
    monkeypatch.setattr(connection, "_pool", None)
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok", "database": "not_configured"}


def test_health_db_up(client, monkeypatch):
    monkeypatch.setattr(connection, "check_db", lambda *a: "up")
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.get_json()["database"] == "up"


def test_health_db_down_returns_503_without_details(client, monkeypatch):
    monkeypatch.setattr(connection, "check_db", lambda *a: "down")
    r = client.get("/api/health")
    assert r.status_code == 503
    assert r.get_json() == {"status": "degraded", "database": "down"}


def test_unknown_api_route_is_json_404(client):
    r = client.get("/api/nope")
    assert r.status_code == 404
    assert r.get_json() == {"error": "Not found"}


def test_security_headers(client):
    r = client.get("/api/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
