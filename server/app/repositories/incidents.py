"""Consultas de incidentes e linha do tempo."""

from __future__ import annotations

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Incident, IncidentSeverity, IncidentStatus

_SEVERITY_ORDER = case(
    {
        IncidentSeverity.critical: 0,
        IncidentSeverity.high: 1,
        IncidentSeverity.medium: 2,
        IncidentSeverity.low: 3,
    },
    value=Incident.severity,
    else_=9,
)


def list_incidents(
    session: Session,
    *,
    status: IncidentStatus | None = None,
    severity: IncidentSeverity | None = None,
    asset_id: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Incident], int]:
    """Lista priorizada por severidade e recência."""
    conditions = []
    if status:
        conditions.append(Incident.status == status)
    if severity:
        conditions.append(Incident.severity == severity)
    if asset_id:
        conditions.append(Incident.asset_id == asset_id)

    total = session.execute(select(func.count()).select_from(Incident).where(*conditions)).scalar_one()
    statement = (
        select(Incident)
        .where(*conditions)
        .order_by(_SEVERITY_ORDER, Incident.opened_at.desc(), Incident.id)
        .limit(limit)
        .offset(offset)
    )
    return list(session.execute(statement).scalars().all()), total


def get_incident(session: Session, incident_id: str) -> Incident | None:
    """Detalhe do incidente com eventos ordenados por criação."""
    statement = (
        select(Incident)
        .options(selectinload(Incident.events))
        .where(Incident.id == incident_id)
    )
    incident = session.execute(statement).scalar_one_or_none()
    if incident is not None:
        incident.events.sort(key=lambda event: (event.created_at, event.id))
    return incident
