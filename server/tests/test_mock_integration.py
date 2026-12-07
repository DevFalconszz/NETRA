import socket

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.mock import MockAdapter
from app.db import get_db
from app.main import app
from app.mock_inventory import import_mock_inventory
from app.models import Asset, AuditEvent, Site, User
from app.setup_admin import provision_first_admin


def test_core_mock_inventory_and_authenticated_api(migrated_engine, monkeypatch):
    provision_first_admin(migrated_engine, "admin.teste", "senha-sintetica-123")

    def no_network(*args, **kwargs):
        raise AssertionError("A integração mock não deve acessar rede")

    with monkeypatch.context() as patch:
        patch.setattr(socket, "socket", no_network)
        assert import_mock_inventory(migrated_engine, MockAdapter()) == 4
        with pytest.raises(ValueError, match="inventário contém dados"):
            import_mock_inventory(migrated_engine, MockAdapter())

    factory = sessionmaker(bind=migrated_engine, expire_on_commit=False)
    def override_db():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            assert client.get("/api/v1/assets").status_code == 401
            login = client.post("/api/v1/auth/login", json={"username": "admin.teste", "password": "senha-sintetica-123"})
            assert login.status_code == 200
            headers = {"Authorization": "Bearer " + login.json()["access_token"]}
            assets = client.get("/api/v1/assets", headers=headers)
            assert assets.status_code == 200
            assert assets.json()["pagination"]["total"] == 4
            assert {asset["status"] for asset in assets.json()["data"]} == {"healthy", "degraded", "down", "unknown"}
            detail = client.get("/api/v1/assets/11111111-1111-4111-8111-111111111111", headers=headers)
            assert len(detail.json()["interfaces"]) == 2
            assert len(detail.json()["services"]) == 2
        with factory() as db:
            assert db.scalar(select(func.count()).select_from(User)) == 1
            assert db.scalar(select(func.count()).select_from(Asset)) == 4
            assert db.scalar(select(func.count()).select_from(AuditEvent)) >= 3
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_existing_inventory_is_never_overwritten(migrated_engine):
    with Session(migrated_engine) as db:
        db.add(Site(id="00000000-0000-4000-8000-000000000000", name="existente"))
        db.commit()
    with pytest.raises(ValueError, match="inventário contém dados"):
        import_mock_inventory(migrated_engine, MockAdapter())
    with Session(migrated_engine) as db:
        assert db.scalar(select(func.count()).select_from(Site)) == 1
        assert db.scalar(select(func.count()).select_from(Asset)) == 0


def test_failed_import_rolls_back_entire_snapshot(migrated_engine):
    adapter = MockAdapter()
    asset = next(item for item in adapter._assets if item.interfaces)
    invalid = asset.model_copy(update={"interfaces": (asset.interfaces[0], asset.interfaces[0])})
    adapter._assets = (invalid,)
    with pytest.raises(IntegrityError):
        import_mock_inventory(migrated_engine, adapter)
    with Session(migrated_engine) as db:
        assert db.scalar(select(func.count()).select_from(Site)) == 0
        assert db.scalar(select(func.count()).select_from(Asset)) == 0
