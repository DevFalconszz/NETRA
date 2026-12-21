import json
from pathlib import Path

import yaml
from fastapi.testclient import TestClient
from jsonschema import RefResolver
from openapi_schema_validator import OAS30Validator
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.api.integrations import get_integration_service
from app.core.sessions import create_session
from app.db import get_db
from app.integrations.service import IntegrationService
from app.integrations.vault import CredentialVault, Entry
from app.main import app
from app.models import AuditAction, AuditEvent, User, UserRole
from tests.fake_equipment import KEY, FakeEquipment, pfsense_routes, unifi_routes

SPEC = yaml.safe_load((Path(__file__).resolve().parents[2] / "contracts" / "openapi.yaml").read_text())


def validate(schema_name, data):
    OAS30Validator(SPEC["components"]["schemas"][schema_name], resolver=RefResolver.from_schema(SPEC)).validate(data)


def setup_users(factory):
    with factory() as db:
        viewer = User(username="viewer", password_hash="x", role=UserRole.viewer)
        admin = User(username="admin", password_hash="x", role=UserRole.admin)
        db.add_all([viewer, admin])
        db.commit()
        return ({"Authorization": "Bearer " + create_session(db, viewer).access_token},
                {"Authorization": "Bearer " + create_session(db, admin).access_token})


def test_integrations_api_end_to_end(migrated_engine, tmp_path):
    factory = sessionmaker(bind=migrated_engine, expire_on_commit=False)
    viewer, admin = setup_users(factory)

    def override_db():
        with factory() as db:
            yield db

    with FakeEquipment(tmp_path / "u", unifi_routes()) as unifi, \
            FakeEquipment(tmp_path / "p", pfsense_routes(), header="X-API-Key") as pfsense:
        vault = CredentialVault(tmp_path / "vault")
        vault.put("unifi", Entry("unifi", unifi.url, unifi.fingerprint, KEY))
        vault.put("pfsense", Entry("pfsense", pfsense.url, pfsense.fingerprint, KEY))
        service = IntegrationService(vault, timeout=3, cache_seconds=0)
        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[get_integration_service] = lambda: service
        try:
            with TestClient(app) as client:
                for path in ("/integrations", "/integrations/link", "/integrations/pfsense", "/integrations/unifi", "/integrations/unifi/clients"):
                    assert client.get("/api/v1" + path).status_code == 401
                listing = client.get("/api/v1/integrations", headers=viewer)
                assert listing.status_code == 200
                validate("IntegrationStatusList", listing.json())
                assert {r["name"]: r["state"] for r in listing.json()["data"]} == {"unifi": "connected", "pfsense": "connected"}

                link = client.get("/api/v1/integrations/link", headers=viewer)
                validate("LinkStatus", link.json())
                assert link.json()["overall"] == "down" and link.json()["gateways"][0]["latency_ms"] == 16.2

                overview = client.get("/api/v1/integrations/pfsense", headers=viewer)
                validate("PfSenseResponse", overview.json())
                assert overview.json()["version"] == "2.9.2" and overview.json()["data"]["system"]["cpu_percent"] == 7

                devices = client.get("/api/v1/integrations/unifi", headers=viewer)
                validate("UnifiResponse", devices.json())
                body = devices.json()
                assert body["data"]["site_name"] == "Default" and body["data"]["clients"]["total"] == 3

                # dados pessoais: só administrador
                assert client.get("/api/v1/integrations/unifi/clients", headers=viewer).status_code == 403
                clients = client.get("/api/v1/integrations/unifi/clients", headers=admin)
                assert clients.status_code == 200
                validate("UnifiClientsResponse", clients.json())
                assert len(clients.json()["data"]) == 3

                # nada sensível em nenhuma resposta
                text = json.dumps([r.json() for r in (listing, link, overview, devices, clients)])
                for secret in (KEY, unifi.url, pfsense.url, unifi.fingerprint, "AA:BB:CC", "00:11:22", "macAddress"):
                    assert secret not in text

            with factory() as db:
                events = db.execute(select(AuditEvent).where(AuditEvent.resource_type == "integration")).scalars().all()
                assert {e.resource_id for e in events} >= {"all", "link", "pfsense", "unifi", "unifi-clients"}
                assert all(e.action == AuditAction.read for e in events)
            assert not [m for m, _ in unifi.requests + pfsense.requests if m != "GET"]   # nenhuma escrita nos equipamentos
        finally:
            app.dependency_overrides.pop(get_db, None)
            app.dependency_overrides.pop(get_integration_service, None)


def test_not_configured_is_explicit_and_never_healthy(migrated_engine, tmp_path):
    factory = sessionmaker(bind=migrated_engine, expire_on_commit=False)
    viewer, _ = setup_users(factory)

    def override_db():
        with factory() as db:
            yield db

    service = IntegrationService(CredentialVault(tmp_path / "vazio"), timeout=1, cache_seconds=0)
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_integration_service] = lambda: service
    try:
        with TestClient(app) as client:
            link = client.get("/api/v1/integrations/link", headers=viewer).json()
            assert link["state"] == "not_configured" and link["overall"] == "unknown" and link["gateways"] == []
            for path, schema in (("pfsense", "PfSenseResponse"), ("unifi", "UnifiResponse")):
                response = client.get(f"/api/v1/integrations/{path}", headers=viewer)
                validate(schema, response.json())
                assert response.json()["state"] == "not_configured" and response.json()["data"] is None
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_integration_service, None)


def test_scopes_viewer_has_integrations_but_not_clients():
    from app.core.authorization import role_allows

    assert role_allows(UserRole.viewer, "integrations:read") and not role_allows(UserRole.viewer, "clients:read")
    assert role_allows(UserRole.admin, "clients:read") and role_allows(UserRole.admin, "integrations:read")
