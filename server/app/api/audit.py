"""Consulta administrativa de auditoria; não expõe segredos nem payloads."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, field_validator
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.core.authorization import require_scope
from app.core.logging import trace_id_var
from app.db import get_db
from app.models import AuditAction, AuditEvent, AuditResult, User
from app.repositories.audit import list_audit_events

router = APIRouter(prefix="/audit", tags=["Audit"])


class AuditEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    actor_id: UUID | None
    action: AuditAction
    resource_type: str
    resource_id: str | None
    result: AuditResult
    trace_id: str
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def sqlite_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


class Pagination(BaseModel):
    limit: int
    offset: int
    total: int


class AuditList(BaseModel):
    data: list[AuditEventResponse]
    pagination: Pagination


def _audit_read(db: Session, user: User) -> None:
    db.add(AuditEvent(actor_id=user.id, action=AuditAction.read, resource_type="audit",
                      result=AuditResult.success, trace_id=trace_id_var.get()))
    # Não enviar a consulta se o próprio acesso não puder ser auditado.
    db.commit()


@router.get("", response_model=AuditList, responses={400: {"description": "Janela inválida"}, 401: {"description": "Não autenticado"}, 403: {"description": "Sem permissão"}})
def audit_list(
    limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
    actor_id: UUID | None = None, action: AuditAction | None = None,
    date_from: datetime | None = Query(None, alias="from"),
    date_to: datetime | None = Query(None, alias="to"),
    user: User = Depends(require_scope("audit:read")), db: Session = Depends(get_db),
) -> AuditList:
    for value in (date_from, date_to):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ApiError(400, "invalid_request", "Datas devem incluir fuso horário.")
    if date_from is not None and date_to is not None and date_from > date_to:
        raise ApiError(400, "invalid_request", "A janela deve ser ordenada.")
    rows, total = list_audit_events(db, actor_id=str(actor_id) if actor_id else None,
                                    action=action, date_from=date_from, date_to=date_to,
                                    limit=limit, offset=offset)
    result = AuditList(data=[AuditEventResponse.model_validate(row) for row in rows],
                       pagination=Pagination(limit=limit, offset=offset, total=total))
    _audit_read(db, user)
    return result
