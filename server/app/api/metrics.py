"""Métricas locais somente leitura; nenhuma coleta externa é executada."""

from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.core.authorization import require_scope
from app.core.logging import trace_id_var
from app.db import get_db
from app.models import (
    Asset,
    AuditAction,
    AuditEvent,
    AuditResult,
    MetricName,
    MetricUnit,
    User,
)
from app.repositories.metrics import latest_by_metric, list_series

router = APIRouter(prefix="/assets/{asset_id}/metrics", tags=["Metrics"])

_UNITS = {
    MetricName.cpu: MetricUnit.percent,
    MetricName.memory: MetricUnit.percent,
    MetricName.uptime: MetricUnit.seconds,
    MetricName.latency: MetricUnit.milliseconds,
    MetricName.packet_loss: MetricUnit.percent,
}


def _utc(value: datetime) -> datetime:
    # SQLite guarda as datas do projeto em UTC sem fuso explícito.
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _audit(db: Session, user: User, asset_id: UUID | None, result: AuditResult) -> None:
    db.add(AuditEvent(actor_id=user.id, action=AuditAction.read, resource_type="metric",
                      resource_id=str(asset_id) if asset_id else None,
                      result=result, trace_id=trace_id_var.get()))
    db.commit()  # Não entregar dados se a auditoria falhar.


def _require_asset(db: Session, user: User, asset_id: UUID) -> None:
    exists = db.scalar(select(Asset.id).where(Asset.id == str(asset_id)))
    if exists is None:
        _audit(db, user, None, AuditResult.denied)
        raise ApiError(404, "not_found", "Recurso não encontrado.")


class MetricValue(BaseModel):
    value: float
    unit: MetricUnit


class LatestMetrics(BaseModel):
    asset_id: UUID
    captured_at: datetime | None
    metrics: dict[str, MetricValue]


class MetricPoint(BaseModel):
    captured_at: datetime
    value: float


class MetricSeries(BaseModel):
    asset_id: UUID
    metric: MetricName
    unit: MetricUnit
    date_from: datetime = Field(serialization_alias="from")
    date_to: datetime = Field(serialization_alias="to")
    samples: list[MetricPoint]


@router.get("/latest", response_model=LatestMetrics, responses={401: {"description": "Não autenticado"}, 403: {"description": "Sem permissão"}, 404: {"description": "Ativo não encontrado"}})
def latest(asset_id: UUID, metric: MetricName | None = None,
           user: User = Depends(require_scope("metrics:read")), db: Session = Depends(get_db)) -> LatestMetrics:
    _require_asset(db, user, asset_id)
    _, readings = latest_by_metric(db, str(asset_id))
    if metric is not None:
        readings = {name: sample for name, sample in readings.items() if name == metric}
    captured_at = max((_utc(sample.captured_at) for sample in readings.values()), default=None)
    result = LatestMetrics(asset_id=asset_id, captured_at=captured_at,
                           metrics={name.value: MetricValue(value=sample.value, unit=sample.unit)
                                    for name, sample in readings.items()})
    _audit(db, user, asset_id, AuditResult.success)
    return result


@router.get("", response_model=MetricSeries, responses={400: {"description": "Janela inválida"}, 401: {"description": "Não autenticado"}, 403: {"description": "Sem permissão"}, 404: {"description": "Ativo não encontrado"}})
def history(asset_id: UUID, metric: MetricName, date_from: datetime | None = Query(None, alias="from"),
            date_to: datetime | None = Query(None, alias="to"), limit: int = Query(240, ge=1, le=1000),
            user: User = Depends(require_scope("metrics:read")), db: Session = Depends(get_db)) -> MetricSeries:
    for value in (date_from, date_to):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ApiError(400, "invalid_request", "Datas devem incluir fuso horário.")
    end = _utc(date_to) if date_to is not None else datetime.now(timezone.utc)
    start = _utc(date_from) if date_from is not None else end - timedelta(hours=1)
    if start > end or end - start > timedelta(days=7):
        raise ApiError(400, "invalid_request", "A janela deve ser ordenada e não exceder sete dias.")
    _require_asset(db, user, asset_id)
    rows = list_series(db, str(asset_id), metric, date_from=start, date_to=end, limit=limit)
    result = MetricSeries(asset_id=asset_id, metric=metric, unit=_UNITS[metric], date_from=start, date_to=end,
                          samples=[MetricPoint(captured_at=_utc(row.captured_at), value=row.value) for row in rows])
    _audit(db, user, asset_id, AuditResult.success)
    return result
