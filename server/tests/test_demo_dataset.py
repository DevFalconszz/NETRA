import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.db import get_db
from app.demo_dataset import import_demo_dataset
from app.main import app
from app.models import Asset, AuditEvent, Incident, IncidentEvent, MetricSample, Site, User
from app.setup_admin import provision_first_admin


def test_setup_demo_login_and_read_full_dataset(migrated_engine):
    provision_first_admin(migrated_engine, "operador.teste", "senha-sintetica-123")
    counts = import_demo_dataset(migrated_engine)
    assert counts["users"] == 0
    assert (counts["assets"], counts["metric_samples"], counts["incidents"], counts["incident_events"]) == (4, 19, 3, 5)
    with Session(migrated_engine) as db:
        assert db.scalar(select(func.count()).select_from(User)) == 1
        assert db.scalar(select(func.count()).select_from(IncidentEvent).where(IncidentEvent.actor_id.is_not(None))) == 0
        assert db.scalar(select(func.count()).select_from(AuditEvent).where(AuditEvent.resource_type == "demo_dataset")) == 1
    factory = sessionmaker(bind=migrated_engine)

    def test_db():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = test_db
    try:
        with TestClient(app) as client:
            login = client.post("/api/v1/auth/login", json={"username": "operador.teste", "password": "senha-sintetica-123"})
            assert login.status_code == 200
            headers = {"Authorization": "Bearer " + login.json()["access_token"]}
            assert client.get("/api/v1/assets", headers=headers).json()["pagination"]["total"] == 4
            metric = client.get("/api/v1/assets/11111111-1111-4111-8111-111111111111/metrics/latest", headers=headers)
            assert metric.status_code == 200 and metric.json()["metrics"]
            assert client.get("/api/v1/incidents", headers=headers).json()["pagination"]["total"] == 3
            detail = client.get("/api/v1/incidents/66666666-6666-4666-8666-666666666662", headers=headers)
            assert detail.status_code == 200 and len(detail.json()["events"]) == 2
            assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204
            assert client.get("/api/v1/assets", headers=headers).status_code == 401
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_refuses_before_setup_and_repeated_load_without_deleting(migrated_engine):
    with pytest.raises(ValueError):
        import_demo_dataset(migrated_engine)
    provision_first_admin(migrated_engine, "operador.teste", "senha-sintetica-123")
    import_demo_dataset(migrated_engine)
    with pytest.raises(ValueError):
        import_demo_dataset(migrated_engine)
    with Session(migrated_engine) as db:
        assert db.scalar(select(func.count()).select_from(Asset)) == 4
        assert db.scalar(select(func.count()).select_from(MetricSample)) == 19
        assert db.scalar(select(func.count()).select_from(Incident)) == 3


def test_environment_guard_prevents_load(migrated_engine, monkeypatch):
    from app.core.config import get_settings

    settings = get_settings().model_copy(update={"env": "production"})
    monkeypatch.setattr("app.demo_dataset.get_settings", lambda: settings)
    with pytest.raises(ValueError):
        import_demo_dataset(migrated_engine)


def test_failed_import_rolls_back_all_changes(migrated_engine, monkeypatch):
    provision_first_admin(migrated_engine, "operador.teste", "senha-sintetica-123")

    def fail_after_insert(db, *, include_users):
        db.add(Site(id="22222222-2222-4222-8222-222222222222", name="Sintético"))
        db.flush()
        raise RuntimeError("falha sintética")

    monkeypatch.setattr("app.demo_dataset._insert_fixtures", fail_after_insert)
    with pytest.raises(RuntimeError):
        import_demo_dataset(migrated_engine)
    with Session(migrated_engine) as db:
        assert db.scalar(select(func.count()).select_from(Site)) == 0
        assert db.scalar(select(func.count()).select_from(User)) == 1
