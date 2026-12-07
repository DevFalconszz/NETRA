"""Consultas de auditoria."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AuditAction, AuditEvent


def _storage_time(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def list_audit_events(
    session: Session,
    *,
    actor_id: str | None = None,
    action: AuditAction | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[AuditEvent], int]:
    """Eventos mais recentes primeiro, com filtros opcionais."""
    conditions = []
    if actor_id:
        conditions.append(AuditEvent.actor_id == actor_id)
    if action:
        conditions.append(AuditEvent.action == action)
    if date_from is not None:
        conditions.append(AuditEvent.created_at >= _storage_time(date_from))
    if date_to is not None:
        conditions.append(AuditEvent.created_at <= _storage_time(date_to))

    total = session.execute(select(func.count()).select_from(AuditEvent).where(*conditions)).scalar_one()
    statement = (
        select(AuditEvent)
        .where(*conditions)
        .order_by(AuditEvent.created_at.desc(), AuditEvent.id)
        .limit(limit)
        .offset(offset)
    )
    return list(session.execute(statement).scalars().all()), total
