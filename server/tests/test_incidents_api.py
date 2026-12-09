from pathlib import Path

import yaml
from fastapi.testclient import TestClient
from jsonschema import RefResolver
from openapi_schema_validator import OAS30Validator
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.core.sessions import create_session, revoke_access
from app.db import get_db
from app.main import app
from app.models import AuditAction, AuditEvent, User
from app.seed import seed_database

CRITICAL = "66666666-6666-4666-8666-666666666661"
HIGH = "66666666-6666-4666-8666-666666666662"
RESOLVED = "66666666-6666-4666-8666-666666666663"
ABSENT = "00000000-0000-4000-8000-000000000000"
DOWN = "11111111-1111-4111-8111-111111111113"
SPEC = yaml.safe_load((Path(__file__).resolve().parents[2] / "contracts" / "openapi.yaml").read_text())


def validate(name, payload):
    OAS30Validator(SPEC["components"]["schemas"][name], resolver=RefResolver.from_schema(SPEC)).validate(payload)


def test_incidents_require_session_filter_order_keep_history_and_audit(migrated_engine):
    factory = sessionmaker(bind=migrated_engine, expire_on_commit=False)
    with factory() as db:
        seed_database(db)
        user = db.execute(select(User).where(User.username == "rafael.sintetico")).scalar_one()
        pair = create_session(db, user)

    def override_db():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            assert client.get("/api/v1/incidents").status_code == 401
            headers = {"Authorization": "Bearer " + pair.access_token, "X-Request-ID": "incident-test"}
            listing = client.get("/api/v1/incidents", headers=headers)
            assert listing.status_code == 200
            validate("IncidentList", listing.json())
            assert [item["id"] for item in listing.json()["data"]] == [CRITICAL, HIGH, RESOLVED]
            assert listing.json()["pagination"] == {"limit": 50, "offset": 0, "total": 3}
            assert listing.json()["data"][0]["opened_at"].endswith("Z")

            opened = client.get("/api/v1/incidents?status=open", headers=headers)
            assert [item["id"] for item in opened.json()["data"]] == [CRITICAL]
            severe = client.get("/api/v1/incidents?severity=high", headers=headers)
            assert [item["id"] for item in severe.json()["data"]] == [HIGH]
            by_asset = client.get(f"/api/v1/incidents?asset_id={DOWN}", headers=headers)
            assert [item["id"] for item in by_asset.json()["data"]] == [CRITICAL]

            detail = client.get(f"/api/v1/incidents/{HIGH}", headers=headers)
            assert detail.status_code == 200
            validate("IncidentDetail", detail.json())
            assert [event["type"] for event in detail.json()["events"]] == ["opened", "acknowledged"]
            assert detail.json()["events"][1]["actor_id"] == "88888888-8888-4888-8888-888888888881"
            resolved = client.get(f"/api/v1/incidents/{RESOLVED}", headers=headers)
            assert resolved.json()["status"] == "resolved"
            assert resolved.json()["resolved_at"].endswith("Z")

            assert client.get(f"/api/v1/incidents/{ABSENT}", headers=headers).status_code == 404
            assert client.get("/api/v1/incidents?status=closed", headers=headers).status_code == 422
            assert client.get("/api/v1/incidents?limit=0", headers=headers).status_code == 422
            assert client.get(f"/api/v1/incidents?asset_id={ABSENT}", headers=headers).json()["data"] == []

            with factory() as db:
                events = list(db.execute(select(AuditEvent).where(AuditEvent.action == AuditAction.read, AuditEvent.resource_type == "incident")).scalars())
                assert len(events) == 8
                assert all(event.trace_id == "incident-test" for event in events)
                assert all(pair.access_token not in str(event.__dict__) for event in events)
                denied = [event for event in events if event.result.value == "denied"]
                assert len(denied) == 1 and denied[0].resource_id is None
                revoke_access(db, pair.access_token)
            assert client.get("/api/v1/incidents", headers=headers).status_code == 401
    finally:
        app.dependency_overrides.pop(get_db, None)
