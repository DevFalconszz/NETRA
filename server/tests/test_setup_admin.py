from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.credentials import verify_password
from app.db import get_db
from app.main import app
from app.models import InstallationSetup, User, UserRole
from app.setup_admin import provision_first_admin
from sqlalchemy.orm import sessionmaker


def test_initial_admin_once_even_if_user_deleted(migrated_engine) -> None:
    provision_first_admin(migrated_engine, "admin.teste", "senha-sintetica-123")
    with Session(migrated_engine) as db:
        user = db.execute(select(User)).scalar_one()
        assert user.role == UserRole.admin
        assert verify_password("senha-sintetica-123", user.password_hash)
        assert db.get(InstallationSetup, 1) is not None
        db.execute(delete(User))
        db.commit()
    with pytest.raises(ValueError, match="indisponível"):
        provision_first_admin(migrated_engine, "outro", "senha-sintetica-123")


def test_rejects_existing_users_and_invalid_input(migrated_engine) -> None:
    with pytest.raises(ValueError):
        provision_first_admin(migrated_engine, "INVÁLIDO", "senha-sintetica-123")
    with pytest.raises(ValueError):
        provision_first_admin(migrated_engine, "admin", "curta")
    with Session(migrated_engine) as db:
        db.add(User(username="viewer", password_hash="invalido", role=UserRole.viewer))
        db.commit()
    with pytest.raises(ValueError, match="indisponível"):
        provision_first_admin(migrated_engine, "admin", "senha-sintetica-123")
    with Session(migrated_engine) as db:
        assert db.get(InstallationSetup, 1) is None
        assert db.scalar(select(func.count()).select_from(User)) == 1


def test_concurrent_setup_only_one_admin(migrated_engine) -> None:
    barrier = Barrier(2)
    def attempt(username):
        barrier.wait(timeout=10)
        try:
            provision_first_admin(migrated_engine, username, "senha-sintetica-123")
            return True
        except ValueError:
            return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(pool.map(attempt, ["admin.um", "admin.dois"])) == 1
    with Session(migrated_engine) as db:
        assert db.scalar(select(func.count()).select_from(User)) == 1


def test_no_remote_setup_endpoint() -> None:
    with TestClient(app) as client:
        assert client.post("/api/v1/setup", json={}).status_code == 404


def test_provisioned_admin_can_log_in(migrated_engine) -> None:
    provision_first_admin(migrated_engine, "admin.teste", "senha-sintetica-123")
    factory = sessionmaker(bind=migrated_engine)
    def override_db():
        with factory() as db:
            yield db
    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            result = client.post("/api/v1/auth/login", json={"username": "admin.teste", "password": "senha-sintetica-123"})
            assert result.status_code == 200
            assert result.json()["token_type"] == "Bearer"
    finally:
        app.dependency_overrides.pop(get_db, None)
