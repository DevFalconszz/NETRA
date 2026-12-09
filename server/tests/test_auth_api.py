from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.core.credentials import hash_password
from app.db import get_db
from app.main import app
from app.models import AuditEvent, User, UserRole


def test_login_refresh_reuse_and_logout(migrated_engine) -> None:
    factory = sessionmaker(bind=migrated_engine, expire_on_commit=False)
    with factory() as db:
        db.add(User(username="ana", password_hash=hash_password("senha-sintetica"), role=UserRole.admin))
        db.commit()

    def test_db():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = test_db
    try:
        with TestClient(app) as client:
            wrong = client.post("/api/v1/auth/login", json={"username": "ana", "password": "errada"})
            absent = client.post("/api/v1/auth/login", json={"username": "outra", "password": "errada"})
            assert wrong.status_code == absent.status_code == 401
            assert wrong.json()["error"]["message"] == absent.json()["error"]["message"]
            login = client.post("/api/v1/auth/login", json={"username": "ana", "password": "senha-sintetica"})
            assert login.status_code == 200
            assert login.headers["cache-control"] == "no-store"
            first = login.json()
            assert first["expires_in"] == 900 and first["refresh_expires_in"] == 2592000
            refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]})
            assert refresh.status_code == 200
            second = refresh.json()
            assert second["refresh_token"] != first["refresh_token"]
            assert client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]}).status_code == 401
            assert client.post("/api/v1/auth/logout", headers={"Authorization": "Bearer " + second["access_token"]}).status_code == 401
            again = client.post("/api/v1/auth/login", json={"username": "ana", "password": "senha-sintetica"}).json()
            assert client.post("/api/v1/auth/logout", headers={"Authorization": "Bearer " + again["access_token"]}).status_code == 204
            assert client.post("/api/v1/auth/refresh", json={"refresh_token": again["refresh_token"]}).status_code == 401
        with factory() as db:
            events = list(db.execute(select(AuditEvent).order_by(AuditEvent.created_at, AuditEvent.id)).scalars())
            assert len(events) == 9
            assert sorted(event.result.value for event in events) == ["denied"] * 5 + ["success"] * 4
            assert sum(event.action.value == "login" for event in events) == 7
            assert sum(event.resource_type == "session_refresh" for event in events) == 3
            assert sum(event.action.value == "logout" for event in events) == 2
            assert all(event.trace_id != "-" for event in events)
            denied = [event for event in events if event.result.value == "denied"]
            assert [event.resource_type for event in denied if event.actor_id is not None] == ["session_refresh"]
            for event in events:
                content = str(event.__dict__)
                assert "senha-sintetica" not in content and first["access_token"] not in content
                assert first["refresh_token"] not in content and "errada" not in content
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_login_limits_and_missing_bearer(migrated_engine, monkeypatch) -> None:
    # Fixa a janela do limitador para não cruzar os 300 s durante o teste.
    monkeypatch.setattr("app.core.auth_rate_limit.time.time", lambda: 1_800_000_000)
    factory = sessionmaker(bind=migrated_engine)
    def test_db():
        with factory() as db:
            yield db
    app.dependency_overrides[get_db] = test_db
    try:
        with TestClient(app) as client:
            assert client.post("/api/v1/auth/logout").status_code == 401
            for _ in range(10):
                assert client.post("/api/v1/auth/login", json={"username": "ausente", "password": "x"}).status_code == 401
            blocked = client.post("/api/v1/auth/login", json={"username": "ausente", "password": "x"})
            assert blocked.status_code == 429
            assert int(blocked.headers["retry-after"]) > 0
    finally:
        app.dependency_overrides.pop(get_db, None)
