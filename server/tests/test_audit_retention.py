from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.audit_retention import purge_audit_events
from app.models import AuditAction, AuditEvent, AuditResult


def _event(event_id: str, created_at: datetime, action: AuditAction = AuditAction.read) -> AuditEvent:
    return AuditEvent(id=event_id, action=action, resource_type="test", result=AuditResult.success,
                      trace_id="retention-test", created_at=created_at)


def test_retention_dry_run_preserves_and_apply_removes_only_expired(migrated_engine):
    now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
    with Session(migrated_engine) as db:
        db.add_all([
            _event("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1", now - timedelta(days=91)),
            _event("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa2", now - timedelta(days=90, seconds=1)),
            _event("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa3", now - timedelta(days=89)),
        ])
        db.commit()

        assert purge_audit_events(db, retention_days=90, now=now) == 2
        assert db.scalar(select(func.count()).select_from(AuditEvent)) == 3
        assert db.scalar(select(func.count()).select_from(AuditEvent).where(
            AuditEvent.action == AuditAction.config_change)) == 0

        assert purge_audit_events(db, retention_days=90, apply=True, now=now) == 2
        remaining = list(db.execute(select(AuditEvent).where(
            AuditEvent.action != AuditAction.config_change)).scalars())
        assert [event.id for event in remaining] == ["aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa3"]
        assert purge_audit_events(db, retention_days=90, apply=True, now=now) == 0

    with Session(migrated_engine) as db:
        maintenance = db.execute(select(AuditEvent).where(
            AuditEvent.action == AuditAction.config_change,
            AuditEvent.resource_type == "audit_retention")).scalar_one()
        assert maintenance.result == AuditResult.success
        assert maintenance.trace_id == "audit-retention"


@pytest.mark.parametrize("days", [29, 3651, True, "90", None])
def test_retention_rejects_invalid_window(migrated_engine, days):
    with Session(migrated_engine) as db:
        with pytest.raises(ValueError):
            purge_audit_events(db, retention_days=days)
