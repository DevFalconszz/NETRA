from datetime import datetime, timezone
from pathlib import Path

import yaml
from fastapi.testclient import TestClient
from jsonschema import RefResolver
from openapi_schema_validator import OAS30Validator
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.core.sessions import create_session
from app.db import get_db
from app.main import app
from app.models import AuditAction, AuditEvent, AuditResult, User
from app.seed import seed_database

ADMIN = "88888888-8888-4888-8888-888888888881"
SPEC = yaml.safe_load((Path(__file__).resolve().parents[2] / "contracts" / "openapi.yaml").read_text())


def validate(name, payload):
    OAS30Validator(SPEC["components"]["schemas"][name], resolver=RefResolver.from_schema(SPEC)).validate(payload)


def test_audit_requires_admin_filters_and_registers_read(migrated_engine):
    factory = sessionmaker(bind=migrated_engine, expire_on_commit=False)
    with factory() as db:
        seed_database(db)
        admin = db.execute(select(User).where(User.username == "ana.sintetica")).scalar_one()
        viewer = db.execute(select(User).where(User.username == "rafael.sintetico")).scalar_one()
        admin_pair = create_session(db, admin)
        viewer_pair = create_session(db, viewer)
        db.add_all([
            AuditEvent(id="99999999-9999-4999-8999-999999999991", actor_id=admin.id, action=AuditAction.login,
                       resource_type="session", result=AuditResult.success, trace_id="seed-audit",
                       created_at=datetime(2026, 12, 7, 10, tzinfo=timezone.utc)),
            AuditEvent(id="99999999-9999-4999-8999-999999999992", actor_id=admin.id, action=AuditAction.read,
                       resource_type="asset", resource_id="11111111-1111-4111-8111-111111111111",
                       result=AuditResult.success, trace_id="seed-audit",
                       created_at=datetime(2026, 12, 7, 11, tzinfo=timezone.utc)),
            AuditEvent(id="99999999-9999-4999-8999-999999999993", action=AuditAction.login,
                       resource_type="session", result=AuditResult.denied, trace_id="seed-audit",
                       created_at=datetime(2026, 12, 7, 12, tzinfo=timezone.utc)),
        ])
        db.commit()

    def override_db():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            assert client.get("/api/v1/audit").status_code == 401
            viewer_headers = {"Authorization": "Bearer " + viewer_pair.access_token}
            assert client.get("/api/v1/audit", headers=viewer_headers).status_code == 403

            headers = {"Authorization": "Bearer " + admin_pair.access_token, "X-Request-ID": "audit-test"}
            listing = client.get("/api/v1/audit", headers=headers)
            assert listing.status_code == 200
            validate("AuditList", listing.json())
            assert listing.json()["pagination"] == {"limit": 50, "offset": 0, "total": 3}
            assert [item["id"] for item in listing.json()["data"]] == [
                "99999999-9999-4999-8999-999999999993",
                "99999999-9999-4999-8999-999999999992",
                "99999999-9999-4999-8999-999999999991",
            ]
            assert listing.json()["data"][0]["actor_id"] is None
            assert listing.json()["data"][0]["created_at"].endswith("Z")

            by_action = client.get("/api/v1/audit?action=login", headers=headers)
            assert [item["id"] for item in by_action.json()["data"]] == [
                "99999999-9999-4999-8999-999999999993",
                "99999999-9999-4999-8999-999999999991",
            ]
            by_actor = client.get(f"/api/v1/audit?actor_id={ADMIN}&to=2026-12-07T12:30:00Z", headers=headers)
            assert len(by_actor.json()["data"]) == 2
            window = client.get("/api/v1/audit?from=2026-12-07T10:30:00Z&to=2026-12-07T11:30:00Z", headers=headers)
            assert [item["id"] for item in window.json()["data"]] == ["99999999-9999-4999-8999-999999999992"]
            page = client.get("/api/v1/audit?from=2026-12-07T09:00:00Z&to=2026-12-07T12:30:00Z&limit=1&offset=1", headers=headers)
            assert page.json()["pagination"] == {"limit": 1, "offset": 1, "total": 3}

            assert client.get("/api/v1/audit?from=2026-12-07T10:00:00", headers=headers).status_code == 400
            assert client.get("/api/v1/audit?from=2026-12-07T12:00:00Z&to=2026-12-07T10:00:00Z", headers=headers).status_code == 400
            assert client.get("/api/v1/audit?limit=0", headers=headers).status_code == 422
            assert client.get("/api/v1/audit?actor_id=invalido", headers=headers).status_code == 422

            with factory() as db:
                reads = list(db.execute(select(AuditEvent).where(AuditEvent.resource_type == "audit")).scalars())
                assert len(reads) == 5
                assert all(event.action == AuditAction.read and event.result == AuditResult.success for event in reads)
                assert all(event.trace_id == "audit-test" for event in reads)
                assert all(admin_pair.access_token not in str(event.__dict__) for event in reads)
    finally:
        app.dependency_overrides.pop(get_db, None)
