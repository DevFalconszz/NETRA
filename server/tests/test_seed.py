from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.models import (
    Asset,
    AuditAction,
    AuditEvent,
    AuditResult,
    Incident,
    IncidentEvent,
    Interface,
    MetricSample,
    Service,
    Site,
    User,
)
from app.seed import seed_database

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def _seed_snapshot(engine) -> list[list[dict]]:
    models = (Site, User, Asset, Interface, Service, MetricSample, Incident, IncidentEvent)
    with Session(engine) as session:
        seed_database(session)
        return [
            [{column.name: getattr(row, column.name) for column in model.__table__.columns}
             for row in session.execute(select(model).order_by(model.id)).scalars()]
            for model in models
        ]


def test_seed_is_reproducible_across_databases(tmp_path) -> None:
    snapshots = []
    for name in ("a", "b"):
        url = f"sqlite:///{tmp_path / name}.db"
        config = Config(str(ALEMBIC_INI))
        config.set_main_option("sqlalchemy.url", url)
        command.upgrade(config, "head")
        engine = create_engine(url)
        snapshots.append(_seed_snapshot(engine))
        engine.dispose()
    assert snapshots[0] == snapshots[1]


def test_seed_populates_expected_counts(session: Session) -> None:
    counts = seed_database(session)
    assert counts == {
        "sites": 1,
        "users": 2,
        "assets": 4,
        "interfaces": 5,
        "services": 5,
        "metric_samples": 19,
        "incidents": 3,
        "incident_events": 5,
    }
    assert session.execute(select(func.count()).select_from(Asset)).scalar_one() == 4
    assert session.execute(select(func.count()).select_from(MetricSample)).scalar_one() == 19
    assert session.execute(select(func.count()).select_from(Incident)).scalar_one() == 3
    assert session.execute(select(func.count()).select_from(IncidentEvent)).scalar_one() == 5
    assert session.execute(select(func.count()).select_from(User)).scalar_one() == 2


def test_seed_rejects_nonempty_database_without_deleting_data(session: Session) -> None:
    seed_database(session)
    with pytest.raises(ValueError, match="banco contém dados"):
        seed_database(session)
    assert session.execute(select(func.count()).select_from(Asset)).scalar_one() == 4
    assert session.execute(select(func.count()).select_from(Incident)).scalar_one() == 3


def test_seed_preserves_unrelated_audit_data(session: Session) -> None:
    session.add(AuditEvent(action=AuditAction.read, resource_type="asset", result=AuditResult.success, trace_id="teste"))
    session.commit()
    with pytest.raises(ValueError, match="banco contém dados"):
        seed_database(session)
    assert session.execute(select(func.count()).select_from(AuditEvent)).scalar_one() == 1
    assert session.execute(select(func.count()).select_from(Asset)).scalar_one() == 0


def test_seed_keeps_unknown_status_without_metrics(session: Session) -> None:
    seed_database(session)
    asset = session.execute(select(Asset).where(Asset.name == "SRV-NAS-01")).scalar_one()
    assert asset.status.value == "unknown"
    assert asset.last_seen_at is None
