"""Fixtures compartilhadas dos testes do Core."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.db import get_engine
from app.main import app

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def _migrated_engine(tmp_path: Path) -> Engine:
    url = f"sqlite:///{tmp_path / 'netra-test.db'}"
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "head")
    return create_engine(url)


@pytest.fixture()
def migrated_engine(tmp_path: Path) -> Engine:
    engine = _migrated_engine(tmp_path)
    app.dependency_overrides[get_engine] = lambda: engine
    try:
        yield engine
    finally:
        app.dependency_overrides.pop(get_engine, None)
        engine.dispose()


@pytest.fixture()
def empty_engine(tmp_path: Path) -> Engine:
    engine = create_engine(f"sqlite:///{tmp_path / 'missing.db'}")
    app.dependency_overrides[get_engine] = lambda: engine
    try:
        yield engine
    finally:
        app.dependency_overrides.pop(get_engine, None)
        engine.dispose()


@pytest.fixture()
def session(migrated_engine: Engine):
    factory = sessionmaker(bind=migrated_engine, expire_on_commit=False)
    with factory() as db:
        yield db
