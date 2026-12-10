from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import event, func, select

from app.models import AuditEvent, MetricSample
from app.seed import seed_database
from app.sentinel.retention import purge_metrics


def test_dry_run_and_apply_keep_cutoff_and_audit(session):
    seed_database(session)
    before = session.scalar(select(func.count()).select_from(MetricSample))
    newest = session.scalar(select(func.max(MetricSample.captured_at))).replace(tzinfo=timezone.utc)
    now = newest + timedelta(days=7)
    count = purge_metrics(session, now=now)
    assert 0 < count < before
    assert session.scalar(select(func.count()).select_from(MetricSample)) == before
    assert purge_metrics(session, now=now, apply=True) == count
    assert session.scalar(select(func.count()).select_from(MetricSample)) == before - count
    assert session.scalar(select(func.count()).select_from(MetricSample).where(
        MetricSample.captured_at == newest.replace(tzinfo=None))) > 0
    assert session.scalar(select(func.count()).select_from(AuditEvent).where(
        AuditEvent.resource_type == "metric_retention")) == 1


@pytest.mark.parametrize("days", [True, 6, 0, -1, 3651, 7.0])
def test_invalid_retention_refused(session, days):
    with pytest.raises(ValueError):
        purge_metrics(session, days=days)


def test_naive_clock_and_nonboolean_apply_refused(session):
    with pytest.raises(ValueError):
        purge_metrics(session, now=datetime(2026, 1, 1))
    with pytest.raises(ValueError):
        purge_metrics(session, apply=1)


def test_audit_failure_rolls_back_deletion(session):
    seed_database(session)
    before = session.scalar(select(func.count()).select_from(MetricSample))

    def fail_flush(*args):
        raise RuntimeError("simulação de falha")

    event.listen(session, "before_flush", fail_flush)
    try:
        with pytest.raises(RuntimeError):
            purge_metrics(session, now=datetime(2027, 1, 1, tzinfo=timezone.utc), apply=True)
    finally:
        event.remove(session, "before_flush", fail_flush)
    assert session.scalar(select(func.count()).select_from(MetricSample)) == before
