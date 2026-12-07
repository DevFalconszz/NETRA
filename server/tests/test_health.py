from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlalchemy.engine import Engine

from app.core.config import Settings
from app.main import app

client = TestClient(app)


def test_health_returns_ok_and_version() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == "0.1.0"
    assert datetime.fromisoformat(body["time"].replace("Z", "+00:00"))


def test_readiness_is_not_ready_without_database(empty_engine: Engine) -> None:
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "not_ready"
    assert body["checks"] == {"database": "pending", "migrations": "pending"}


def test_readiness_is_ready_after_migrations(migrated_engine: Engine) -> None:
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["checks"] == {"database": "ok", "migrations": "ok"}


def test_migration_creates_expected_tables(migrated_engine: Engine) -> None:
    tables = set(inspect(migrated_engine).get_table_names())
    expected = {
        "site",
        "asset",
        "interface",
        "service",
        "metric_sample",
        "incident",
        "incident_event",
        "user",
        "session",
        "audit_event",
        "alembic_version",
    }
    assert expected <= tables


def test_openapi_is_available_and_contains_health() -> None:
    response = client.get("/api/v1/openapi.json")
    assert response.status_code == 200
    spec = response.json()
    assert spec["info"]["title"] == "NETRA Core API"
    assert "/api/v1/health" in spec["paths"]
    assert "/api/v1/health/ready" in spec["paths"]


def test_docs_are_available() -> None:
    response = client.get("/api/v1/docs")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_settings_reads_environment(monkeypatch) -> None:
    monkeypatch.setenv("NETRA_VERSION", "9.9.9")
    settings = Settings(_env_file=None)
    assert settings.version == "9.9.9"


def test_settings_have_safe_defaults() -> None:
    settings = Settings(_env_file=None)
    assert settings.env == "development"
    assert settings.api_prefix == "/api/v1"
    assert settings.database_url.startswith("sqlite:///")
