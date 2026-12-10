"""Carga sintética local após setup experimental; nunca cria usuários ou sessões."""

from sqlalchemy import func, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db import engine
from app.models import (
    Asset,
    AuditAction,
    AuditEvent,
    AuditResult,
    Incident,
    IncidentEvent,
    InstallationSetup,
    Interface,
    MetricSample,
    Service,
    Site,
    User,
    UserRole,
)
from app.seed import _insert_fixtures


def import_demo_dataset(database: Engine) -> dict[str, int]:
    """Insere fixtures de leitura em instalação SQLite vazia e provisionada."""
    if get_settings().env != "development" or database.dialect.name != "sqlite":
        raise ValueError("Carga sintética permitida apenas em SQLite de desenvolvimento.")
    with Session(database) as db:
        try:
            db.execute(text("BEGIN IMMEDIATE"))
            admin = db.scalar(select(User).where(User.role == UserRole.admin, User.disabled_at.is_(None)).limit(1))
            if db.get(InstallationSetup, 1) is None or admin is None:
                raise ValueError("É necessário provisionar o administrador antes da carga sintética.")
            for model in (Site, Asset, Interface, Service, MetricSample, Incident, IncidentEvent):
                if db.scalar(select(func.count()).select_from(model)):
                    raise ValueError("Carga recusada: existem dados de inventário ou telemetria.")
            counts = _insert_fixtures(db, include_users=False)
            db.add(AuditEvent(action=AuditAction.config_change, resource_type="demo_dataset",
                              result=AuditResult.success, trace_id="demo-dataset"))
            db.commit()
            return counts
        except Exception:
            db.rollback()
            raise


def main() -> None:
    counts = import_demo_dataset(engine)
    print("Dados sintéticos carregados:", ", ".join(f"{key}={value}" for key, value in counts.items()))


if __name__ == "__main__":
    main()
