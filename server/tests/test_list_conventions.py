"""Convenção de paginação e ordenação (`CON-06`) sobre o seed sintético."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.core.sessions import create_session
from app.db import get_db
from app.main import app
from app.models import User
from app.seed import seed_database

CRITICAL = "66666666-6666-4666-8666-666666666661"
HIGH = "66666666-6666-4666-8666-666666666662"
RESOLVED = "66666666-6666-4666-8666-666666666663"


def test_pagination_has_no_gaps_or_duplicates_and_keeps_priority_order(migrated_engine):
    factory = sessionmaker(bind=migrated_engine, expire_on_commit=False)
    with factory() as db:
        seed_database(db)
        user = db.execute(select(User).where(User.username == "rafael.sintetico")).scalar_one()
        pair = create_session(db, user)
        admin = db.execute(select(User).where(User.username == "ana.sintetica")).scalar_one()
        admin_pair = create_session(db, admin)

    def override_db():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            headers = {"Authorization": "Bearer " + pair.access_token}

            full = client.get("/api/v1/assets", headers=headers).json()
            assert full["pagination"]["total"] == 4
            pages = [
                client.get(f"/api/v1/assets?limit=2&offset={offset}", headers=headers).json()
                for offset in (0, 2)
            ]
            names = [asset["name"] for page in pages for asset in page["data"]]
            assert names == [asset["name"] for asset in full["data"]]
            assert len(names) == len(set(names)) == 4

            pages = [
                client.get(f"/api/v1/incidents?limit=1&offset={offset}", headers=headers).json()
                for offset in range(3)
            ]
            ids = [item["id"] for page in pages for item in page["data"]]
            assert ids == [CRITICAL, HIGH, RESOLVED]
            assert all(page["pagination"]["total"] == 3 for page in pages)

            beyond = client.get("/api/v1/audit?limit=1&offset=999",
                                headers={"Authorization": "Bearer " + admin_pair.access_token})
            assert beyond.status_code == 200
            assert beyond.json()["data"] == []
            assert beyond.json()["pagination"]["offset"] == 999
    finally:
        app.dependency_overrides.pop(get_db, None)
