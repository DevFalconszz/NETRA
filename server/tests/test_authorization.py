from datetime import datetime, timedelta, timezone

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.api.errors import ApiError, api_error_handler
from app.core.authorization import require_scope, role_allows
from app.core.credentials import hash_token
from app.core.sessions import create_session, revoke_access
from app.db import get_db
from app.models import AuthSession, User, UserRole


@pytest.mark.parametrize("role,scope,allowed", [
    (UserRole.viewer, "assets:read", True),
    (UserRole.viewer, "audit:read", False),
    (UserRole.admin, "assets:read", True),
    (UserRole.admin, "audit:read", True),
    (UserRole.admin, "equipment:execute", False),
    ("unknown", "assets:read", False),
])
def test_role_matrix(role, scope, allowed) -> None:
    assert role_allows(role, scope) is allowed


def test_scope_dependencies_enforce_live_session(migrated_engine) -> None:
    factory = sessionmaker(bind=migrated_engine, expire_on_commit=False)
    with factory() as db:
        viewer = User(username="viewer", password_hash="fake", role=UserRole.viewer)
        admin = User(username="admin", password_hash="fake", role=UserRole.admin)
        db.add_all([viewer, admin])
        db.commit()
        viewer_pair = create_session(db, viewer)
        admin_pair = create_session(db, admin)

    test_app = FastAPI()
    test_app.add_exception_handler(ApiError, api_error_handler)

    @test_app.get("/assets")
    def assets(user: User = Depends(require_scope("assets:read"))):
        return {"role": user.role.value}

    @test_app.get("/audit")
    def audit(user: User = Depends(require_scope("audit:read"))):
        return {"role": user.role.value}

    @test_app.get("/unknown")
    def unknown(user: User = Depends(require_scope("unknown:action"))):
        return {"role": user.role.value}

    def override_db():
        with factory() as db:
            yield db

    test_app.dependency_overrides[get_db] = override_db
    with TestClient(test_app) as client:
        assert client.get("/assets").status_code == 401
        assert client.get("/assets", headers={"Authorization": "Basic invalid"}).status_code == 401
        viewer_auth = {"Authorization": f"Bearer {viewer_pair.access_token}"}
        admin_auth = {"Authorization": f"Bearer {admin_pair.access_token}"}
        assert client.get("/assets", headers=viewer_auth).status_code == 200
        assert client.get("/audit", headers=viewer_auth).status_code == 403
        assert client.get("/audit", headers=admin_auth).status_code == 200
        assert client.get("/unknown", headers=admin_auth).status_code == 403
        with factory() as db:
            revoke_access(db, viewer_pair.access_token)
            record = db.execute(select(AuthSession).where(AuthSession.access_hash == hash_token(admin_pair.access_token))).scalar_one()
            record.access_expires_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=1)
            db.commit()
        assert client.get("/assets", headers=viewer_auth).status_code == 401
        assert client.get("/audit", headers=admin_auth).status_code == 401
