"""Consultas de métricas e séries temporais."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MetricName, MetricSample


def _storage_time(value: datetime) -> datetime:
    """SQLite descarta o fuso; comparamos em UTC naive para manter coerência."""
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def latest_by_metric(session: Session, asset_id: str) -> tuple[datetime | None, dict[MetricName, MetricSample]]:
    """Última amostra de cada métrica. Ausência não vira zero."""
    latest: dict[MetricName, MetricSample] = {}
    for metric in MetricName:
        statement = (
            select(MetricSample)
            .where(MetricSample.asset_id == asset_id, MetricSample.metric == metric)
            .order_by(MetricSample.captured_at.desc(), MetricSample.id.desc())
            .limit(1)
        )
        sample = session.execute(statement).scalar_one_or_none()
        if sample is not None:
            latest[metric] = sample

    captured_at = max((sample.captured_at for sample in latest.values()), default=None)
    return captured_at, latest


def list_series(
    session: Session,
    asset_id: str,
    metric: MetricName,
    *,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    limit: int = 240,
) -> list[MetricSample]:
    """Série ordenada por `captured_at`; `limit` mantém as amostras mais recentes."""
    conditions = [MetricSample.asset_id == asset_id, MetricSample.metric == metric]
    if date_from is not None:
        conditions.append(MetricSample.captured_at >= _storage_time(date_from))
    if date_to is not None:
        conditions.append(MetricSample.captured_at <= _storage_time(date_to))

    statement = (
        select(MetricSample)
        .where(*conditions)
        .order_by(MetricSample.captured_at.desc(), MetricSample.id.desc())
        .limit(limit)
    )
    newest_first = list(session.execute(statement).scalars().all())
    return list(reversed(newest_first))
