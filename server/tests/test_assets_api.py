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
SPEC = yaml.safe_load((Path(__file__).resolve().parents[2] / "contracts" / "openapi.yaml").read_text())


def validate_response(schema_name, data):
    validator = OAS30Validator(SPEC["components"]["schemas"][schema_name], resolver=RefResolver.from_schema(SPEC))
    validator.validate(data)


def test_inventory_requires_session_filters_paginates_and_audits(migrated_engine):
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
            assert client.get("/api/v1/assets").status_code == 401
            assert client.get("/api/v1/assets", headers={"Authorization": "Bearer invalido"}).status_code == 401
            headers = {"Authorization": "Bearer " + pair.access_token, "X-Request-ID": "teste-ativo"}
            response = client.get("/api/v1/assets?limit=2&offset=1", headers=headers)
            assert response.status_code == 200
            validate_response("AssetList", response.json())
            assert response.json()["pagination"] == {"limit": 2, "offset": 1, "total": 4}
            assert len(response.json()["data"]) == 2
            assert response.json()["data"][0]["created_at"].endswith("Z")
            assert client.get("/api/v1/assets?status=degraded&type=switch&q=core", headers=headers).json()["pagination"]["total"] == 1
            assert client.get("/api/v1/assets?q=%25", headers=headers).json()["pagination"]["total"] == 0
            assert client.get("/api/v1/assets?limit=0", headers=headers).status_code == 422
            detail = client.get(f"/api/v1/assets/{FW}", headers=headers)
            assert detail.status_code == 200
            validate_response("AssetDetail", detail.json())
            assert len(detail.json()["interfaces"]) == 2
            assert len(detail.json()["services"]) == 2
            assert client.get("/api/v1/assets/00000000-0000-4000-8000-000000000000", headers=headers).status_code == 404
            assert client.get("/api/v1/assets/not-a-uuid", headers=headers).status_code == 422
            with factory() as db:
                events = list(db.execute(select(AuditEvent).where(AuditEvent.action == AuditAction.read)).scalars())
                assert len(events) == 5
                assert all(event.trace_id == "teste-ativo" for event in events)
                assert all(pair.access_token not in str(event.__dict__) for event in events)
                assert any(event.resource_id == FW and event.result.value == "success" for event in events)
                assert any(event.result.value == "denied" and event.resource_id is None for event in events)
                revoke_access(db, pair.access_token)
            assert client.get("/api/v1/assets", headers=headers).status_code == 401
    finally:
        app.dependency_overrides.pop(get_db, None)
