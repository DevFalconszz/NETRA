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

FW = "11111111-1111-4111-8111-111111111111"
NO_DATA = "11111111-1111-4111-8111-111111111114"
ABSENT = "00000000-0000-4000-8000-000000000000"
SPEC = yaml.safe_load((Path(__file__).resolve().parents[2] / "contracts/openapi.yaml").read_text())


def validate(name, payload):
    OAS30Validator(SPEC["components"]["schemas"][name], resolver=RefResolver.from_schema(SPEC)).validate(payload)


def test_metrics_auth_filter_window_empty_and_audit(migrated_engine):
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
            path = f"/api/v1/assets/{FW}/metrics"
            assert client.get(path + "/latest").status_code == 401
            headers = {"Authorization": "Bearer " + pair.access_token, "X-Request-ID": "metric-test"}
            latest = client.get(path + "/latest", headers=headers)
            assert latest.status_code == 200
            validate("LatestMetrics", latest.json())
            assert latest.json()["metrics"]["latency"]["value"] == 13.1
            filtered = client.get(path + "/latest?metric=cpu", headers=headers)
            assert list(filtered.json()["metrics"]) == ["cpu"]
            no_data = client.get(f"/api/v1/assets/{NO_DATA}/metrics/latest", headers=headers)
            assert no_data.json()["metrics"] == {} and no_data.json()["captured_at"] is None
            params = {"metric": "latency", "from": "2026-12-07T11:58:00Z", "to": "2026-12-07T12:00:00Z", "limit": 2}
            series = client.get(path, params=params, headers=headers)
            assert series.status_code == 200
            validate("MetricSeries", series.json())
            assert [point["value"] for point in series.json()["samples"]] == [12.4, 13.1]
            assert series.json()["unit"] == "milliseconds"
            assert series.json()["from"].endswith("Z")
            missing = client.get(f"/api/v1/assets/{NO_DATA}/metrics", params=params, headers=headers)
            assert missing.json()["samples"] == [] and missing.json()["unit"] == "milliseconds"
            assert client.get(f"/api/v1/assets/{ABSENT}/metrics/latest", headers=headers).status_code == 404
            assert client.get(path, params={"metric": "cpu", "from": "2026-12-07T12:00:00"}, headers=headers).status_code == 400
            assert client.get(path, params={"metric": "cpu", "from": "2026-12-01T00:00:00Z", "to": "2026-12-09T00:00:00Z"}, headers=headers).status_code == 400
            assert client.get(path, params={"metric": "cpu", "limit": 0}, headers=headers).status_code == 422
            assert client.get(path, params={"metric": "unsupported"}, headers=headers).status_code == 422
            with factory() as db:
                events = list(db.execute(select(AuditEvent).where(AuditEvent.action == AuditAction.read, AuditEvent.resource_type == "metric")).scalars())
                assert len(events) == 6
                assert all(event.trace_id == "metric-test" for event in events)
                assert all(pair.access_token not in str(event.__dict__) for event in events)
                assert any(event.result.value == "denied" and event.resource_id is None for event in events)
                revoke_access(db, pair.access_token)
            assert client.get(path + "/latest", headers=headers).status_code == 401
    finally:
        app.dependency_overrides.pop(get_db, None)
