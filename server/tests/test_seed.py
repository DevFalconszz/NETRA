from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Asset, Incident, IncidentEvent, MetricSample, User
from app.seed import seed_database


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


def test_seed_is_idempotent(session: Session) -> None:
    seed_database(session)
    seed_database(session)
    assert session.execute(select(func.count()).select_from(Asset)).scalar_one() == 4
    assert session.execute(select(func.count()).select_from(Incident)).scalar_one() == 3


def test_seed_keeps_unknown_status_without_metrics(session: Session) -> None:
    seed_database(session)
    asset = session.execute(select(Asset).where(Asset.name == "SRV-NAS-01")).scalar_one()
    assert asset.status.value == "unknown"
    assert asset.last_seen_at is None
