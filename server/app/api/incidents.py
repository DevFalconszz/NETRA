"""Incidentes locais somente leitura; nenhuma transição é executada no MVP."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, field_validator
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.core.authorization import require_scope
from app.core.logging import trace_id_var
from app.db import get_db
from app.models import (
    AuditAction,
    AuditEvent,
    AuditResult,
    IncidentEventType,
    IncidentSeverity,
    IncidentStatus,
    User,
)
from app.repositories.incidents import get_incident, list_incidents

router = APIRouter(prefix="/incidents", tags=["Incidents"])


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class IncidentEventResponse(ORMModel):
    id: UUID
    incident_id: UUID
    type: IncidentEventType
    message: str
    actor_id: UUID | None
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def sqlite_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


class IncidentResponse(ORMModel):
    id: UUID
    site_id: UUID
    asset_id: UUID | None
    severity: IncidentSeverity
    status: IncidentStatus
    title: str
    description: str | None
    opened_at: datetime
    acknowledged_at: datetime | None
    resolved_at: datetime | None

    @field_validator("opened_at", "acknowledged_at", "resolved_at")
    @classmethod
    def sqlite_utc(cls, value: datetime | None) -> datetime | None:
        return value.replace(tzinfo=timezone.utc) if value is not None and value.tzinfo is None else value


class IncidentDetail(IncidentResponse):
    events: list[IncidentEventResponse]


class Pagination(BaseModel):
    limit: int
    offset: int
    total: int


class IncidentList(BaseModel):
    data: list[IncidentResponse]
    pagination: Pagination


def _audit(db: Session, user: User, resource_id: str | None, result: AuditResult) -> None:
    db.add(AuditEvent(actor_id=user.id, action=AuditAction.read, resource_type="incident",
                      resource_id=resource_id, result=result, trace_id=trace_id_var.get()))
    # Não enviar dados se o registro de auditoria falhar.
    db.commit()


@router.get("", response_model=IncidentList, responses={401: {"description": "Não autenticado"}, 403: {"description": "Sem permissão"}})
def incidents_list(
    limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
    status: IncidentStatus | None = None, severity: IncidentSeverity | None = None,
    asset_id: UUID | None = None,
    user: User = Depends(require_scope("incidents:read")), db: Session = Depends(get_db),
) -> IncidentList:
    rows, total = list_incidents(db, status=status, severity=severity,
                                 asset_id=str(asset_id) if asset_id else None,
                                 limit=limit, offset=offset)
    result = IncidentList(data=[IncidentResponse.model_validate(row) for row in rows],
                          pagination=Pagination(limit=limit, offset=offset, total=total))
    _audit(db, user, None, AuditResult.success)
    return result


@router.get("/{incident_id}", response_model=IncidentDetail, responses={401: {"description": "Não autenticado"}, 403: {"description": "Sem permissão"}, 404: {"description": "Não encontrado"}})
def incidents_detail(incident_id: UUID, user: User = Depends(require_scope("incidents:read")),
                     db: Session = Depends(get_db)) -> IncidentDetail:
    row = get_incident(db, str(incident_id))
    if row is None:
        _audit(db, user, None, AuditResult.denied)
        raise ApiError(404, "not_found", "Recurso não encontrado.")
    result = IncidentDetail.model_validate(row)
    _audit(db, user, str(incident_id), AuditResult.success)
    return result
