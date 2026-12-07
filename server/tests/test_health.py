from datetime import datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import Engine

from app.core.config import Settings
from app.db import get_engine
from app.main import app

client = TestClient(app)

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def _migrated_engine(tmp_path: Path) -> Engine:
    url = f"sqlite:///{tmp_path / 'netra-test.db'}"
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "head")
    return create_engine(url)


@pytest.fixture()
def migrated_engine(tmp_path: Path) -> Engine:
    engine = _migrated_engine(tmp_path)
    app.dependency_overrides[get_engine] = lambda: engine
    try:
        yield engine
    finally:
        app.dependency_overrides.pop(get_engine, None)
        engine.dispose()


@pytest.fixture()
def empty_engine(tmp_path: Path) -> Engine:
    engine = create_engine(f"sqlite:///{tmp_path / 'missing.db'}")
    app.dependency_overrides[get_engine] = lambda: engine
    try:
        yield engine
    finally:
        app.dependency_overrides.pop(get_engine, None)
        engine.dispose()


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
