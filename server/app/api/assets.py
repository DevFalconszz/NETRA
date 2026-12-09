"""Inventário experimental de leitura, restrito a sessões autorizadas."""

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
    AssetSource,
    AssetStatus,
    AssetType,
    AuditAction,
    AuditEvent,
    AuditResult,
    InterfaceStatus,
    Protocol,
    ServiceState,
    User,
)
from app.repositories.assets import get_asset, list_assets

router = APIRouter(prefix="/assets", tags=["Assets"])


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class AssetResponse(ORMModel):
    id: UUID
    site_id: UUID
    name: str
    type: AssetType
    vendor: str | None
    model: str | None
    status: AssetStatus
    source: AssetSource
    last_seen_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @field_validator("last_seen_at", "created_at", "updated_at")
    @classmethod
    def sqlite_utc(cls, value: datetime | None) -> datetime | None:
        return value.replace(tzinfo=timezone.utc) if value is not None and value.tzinfo is None else value


class InterfaceResponse(ORMModel):
    id: UUID
    asset_id: UUID
    name: str
    mac: str | None
    ip_address: str | None
    prefix: int | None
    vlan_id: int | None
    status: InterfaceStatus


class ServiceResponse(ORMModel):
    id: UUID
    asset_id: UUID
    name: str
    protocol: Protocol
    port: int | None
    state: ServiceState


class AssetDetail(AssetResponse):
    interfaces: list[InterfaceResponse]
    services: list[ServiceResponse]


class Pagination(BaseModel):
    limit: int
    offset: int
    total: int


class AssetList(BaseModel):
    data: list[AssetResponse]
    pagination: Pagination


def _audit(db: Session, user: User, resource_id: str | None, result: AuditResult) -> None:
    db.add(AuditEvent(actor_id=user.id, action=AuditAction.read, resource_type="asset",
                      resource_id=resource_id, result=result, trace_id=trace_id_var.get()))
    # Não enviar dados se o registro de auditoria falhar.
    db.commit()


@router.get("", response_model=AssetList, responses={401: {"description": "Não autenticado"}, 403: {"description": "Sem permissão"}})
def assets_list(
    limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
    site_id: UUID | None = None, status: AssetStatus | None = None,
    type: AssetType | None = None, q: str | None = Query(None, max_length=120),
    user: User = Depends(require_scope("assets:read")), db: Session = Depends(get_db),
) -> AssetList:
    rows, total = list_assets(db, site_id=str(site_id) if site_id else None, status=status,
                              asset_type=type, query=q, limit=limit, offset=offset)
    result = AssetList(data=[AssetResponse.model_validate(row) for row in rows],
                       pagination=Pagination(limit=limit, offset=offset, total=total))
    _audit(db, user, None, AuditResult.success)
    return result


@router.get("/{asset_id}", response_model=AssetDetail, responses={401: {"description": "Não autenticado"}, 403: {"description": "Sem permissão"}, 404: {"description": "Não encontrado"}})
def assets_detail(asset_id: UUID, user: User = Depends(require_scope("assets:read")),
                  db: Session = Depends(get_db)) -> AssetDetail:
    row = get_asset(db, str(asset_id))
    if row is None:
        _audit(db, user, None, AuditResult.denied)
        raise ApiError(404, "not_found", "Recurso não encontrado.")
    result = AssetDetail.model_validate(row)
    _audit(db, user, str(asset_id), AuditResult.success)
    return result
