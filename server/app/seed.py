"""Popula o banco com o dataset sintético versionado.

Uso (depois de `alembic upgrade head`):

    python -m app.seed

O comando exige banco vazio e nunca apaga dados. Use apenas ambiente local
descartável; as fixtures não contêm dados reais.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import (
    Asset,
    AssetSource,
    AssetStatus,
    AssetType,
    AuditEvent,
    AuthRateBucket,
    AuthSession,
    ConsumedRefreshToken,
    Incident,
    IncidentEvent,
    IncidentEventType,
    IncidentSeverity,
    IncidentStatus,
    InstallationSetup,
    Interface,
    InterfaceStatus,
    MetricName,
    MetricSample,
    MetricUnit,
    Protocol,
    Service,
    ServiceState,
    Site,
    User,
    UserRole,
)

FIXTURES = Path(__file__).resolve().parents[2] / "contracts" / "fixtures" / "mvp"


def _load(name: str) -> list[dict[str, Any]]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _dt(value: str | None) -> datetime | None:
    if value is None:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def seed_database(session: Session) -> dict[str, int]:
    """Carrega fixtures somente quando todas as tabelas estão vazias."""
    for model in (
        AuditEvent,
        IncidentEvent,
        Incident,
        MetricSample,
        Service,
        Interface,
        Asset,
        AuthSession,
        AuthRateBucket,
        ConsumedRefreshToken,
        InstallationSetup,
        User,
        Site,
    ):
        if session.execute(select(func.count()).select_from(model)).scalar_one():
            raise ValueError("Seed recusado: o banco contém dados; use um banco vazio e descartável.")

    counts = _insert_fixtures(session, include_users=True)
    session.commit()
    return counts


def _insert_fixtures(session: Session, *, include_users: bool) -> dict[str, int]:
    """Adiciona fixtures sem commit; chamador deve controlar transação e pré-condições."""

    sites = _load("sites.json")
    users = _load("users.json")
    assets = _load("assets.json")
    interfaces = _load("interfaces.json")
    services = _load("services.json")
    samples = _load("metric-samples.json")
    incidents = _load("incidents.json")

    for row in sites:
        session.add(Site(id=row["id"], name=row["name"], description=row.get("description"), created_at=_dt(row["created_at"])))

    for row in users if include_users else ():
        session.add(
            User(
                id=row["id"],
                username=row["username"],
                password_hash=row["password_hash"],
                role=UserRole(row["role"]),
                created_at=_dt(row["created_at"]),
                disabled_at=_dt(row.get("disabled_at")),
            )
        )

    for row in assets:
        session.add(
            Asset(
                id=row["id"],
                site_id=row["site_id"],
                name=row["name"],
                type=AssetType(row["type"]),
                vendor=row.get("vendor"),
                model=row.get("model"),
                status=AssetStatus(row["status"]),
                source=AssetSource(row["source"]),
                last_seen_at=_dt(row.get("last_seen_at")),
                created_at=_dt(row["created_at"]),
                updated_at=_dt(row["updated_at"]),
            )
        )

    for row in interfaces:
        session.add(
            Interface(
                id=row["id"],
                asset_id=row["asset_id"],
                name=row["name"],
                mac=row.get("mac"),
                ip_address=row.get("ip_address"),
                prefix=row.get("prefix"),
                vlan_id=row.get("vlan_id"),
                status=InterfaceStatus(row["status"]),
            )
        )

    for row in services:
        session.add(
            Service(
                id=row["id"],
                asset_id=row["asset_id"],
                name=row["name"],
                protocol=Protocol(row["protocol"]),
                port=row.get("port"),
                state=ServiceState(row["state"]),
            )
        )

    for row in samples:
        captured_at = _dt(row["captured_at"])
        session.add(
            MetricSample(
                id=row["id"],
                asset_id=row["asset_id"],
                metric=MetricName(row["metric"]),
                value=float(row["value"]),
                unit=MetricUnit(row["unit"]),
                captured_at=captured_at,
                # Sem campo explícito, o seed usa o mesmo instante para não
                # depender do relógio da máquina e permanecer reproduzível.
                received_at=_dt(row.get("received_at")) or captured_at,
            )
        )

    event_count = 0
    for row in incidents:
        session.add(
            Incident(
                id=row["id"],
                site_id=row["site_id"],
                asset_id=row.get("asset_id"),
                severity=IncidentSeverity(row["severity"]),
                status=IncidentStatus(row["status"]),
                title=row["title"],
                description=row.get("description"),
                opened_at=_dt(row["opened_at"]),
                acknowledged_at=_dt(row.get("acknowledged_at")),
                resolved_at=_dt(row.get("resolved_at")),
            )
        )
        for event in row.get("events", []):
            session.add(
                IncidentEvent(
                    id=event["id"],
                    incident_id=event["incident_id"],
                    type=IncidentEventType(event["type"]),
                    message=event["message"],
                    # No modo de demonstração os usuários da fixture não existem.
                    actor_id=event.get("actor_id") if include_users else None,
                    created_at=_dt(event["created_at"]),
                )
            )
            event_count += 1

    return {
        "sites": len(sites),
        "users": len(users) if include_users else 0,
        "assets": len(assets),
        "interfaces": len(interfaces),
        "services": len(services),
        "metric_samples": len(samples),
        "incidents": len(incidents),
        "incident_events": event_count,
    }


def main() -> None:
    with SessionLocal() as session:
        counts = seed_database(session)
    print("Seed concluído:", ", ".join(f"{name}={value}" for name, value in counts.items()))


if __name__ == "__main__":
    main()
