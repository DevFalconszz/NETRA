"""Consultas de inventário."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Asset, AssetStatus, AssetType


def list_assets(
    session: Session,
    *,
    site_id: str | None = None,
    status: AssetStatus | None = None,
    asset_type: AssetType | None = None,
    query: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Asset], int]:
    """Lista ativos ordenados por nome, com filtros e total para paginação."""
    conditions = []
    if site_id:
        conditions.append(Asset.site_id == site_id)
    if status:
        conditions.append(Asset.status == status)
    if asset_type:
        conditions.append(Asset.type == asset_type)
    if query:
        escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        conditions.append(Asset.name.ilike(f"%{escaped}%", escape="\\"))

    total = session.execute(select(func.count()).select_from(Asset).where(*conditions)).scalar_one()
    statement = (
        select(Asset)
        .where(*conditions)
        .order_by(Asset.name, Asset.id)
        .limit(limit)
        .offset(offset)
    )
    return list(session.execute(statement).scalars().all()), total


def get_asset(session: Session, asset_id: str) -> Asset | None:
    """Detalhe com interfaces e serviços carregados."""
    statement = (
        select(Asset)
        .options(selectinload(Asset.interfaces), selectinload(Asset.services))
        .where(Asset.id == asset_id)
    )
    return session.execute(statement).scalar_one_or_none()
