"""Endpoints de saúde: liveness e readiness separados."""

from datetime import datetime, timezone
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from app.api.models import Health, Readiness
from app.core.config import get_settings
from app.db import get_engine
from app.paths import resource_dir

router = APIRouter(tags=["Health"])


def _database_and_migrations(engine: Engine) -> tuple[str, str]:
    """Retorna (database, migrations) como ok, pending ou error."""
    backend = engine.url.get_backend_name()
    database = engine.url.database
    if backend == "sqlite" and database and database != ":memory:" and not Path(database).exists():
        return "pending", "pending"

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        return "error", "pending"

    try:
        tables = inspect(engine).get_table_names()
    except Exception:
        return "error", "pending"

    if "alembic_version" not in tables:
        return "ok", "pending"

    try:
        with engine.connect() as connection:
            versions = set(connection.execute(text("SELECT version_num FROM alembic_version")).scalars())
        config = Config()
        config.set_main_option("script_location", str(resource_dir() / "migrations"))
        heads = set(ScriptDirectory.from_config(config).get_heads())
    except Exception:
        return "error", "pending"

    return ("ok", "ok") if heads and versions == heads else ("ok", "pending")


@router.get(
    "/health",
    response_model=Health,
    summary="Saúde do processo",
    description="Retorna estado básico sem expor detalhe interno, segredo ou stack trace.",
)
def get_health() -> Health:
    """Liveness: o processo está vivo e consegue responder."""
    return Health(
        status="ok",
        version=get_settings().version,
        time=datetime.now(timezone.utc),
    )


@router.get(
    "/health/ready",
    response_model=Readiness,
    summary="Prontidão para receber tráfego",
    description=(
        "Verifica banco e migrações. Enquanto o banco ou o schema não estiverem "
        "presentes (CORE-05), o serviço responde 503 de forma honesta."
    ),
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": Readiness,
            "description": "Dependência pendente ou indisponível.",
        }
    },
)
def get_readiness(response: Response, engine: Engine = Depends(get_engine)) -> Readiness:
    """Readiness: dependências prontas para atender tráfego real."""
    database, migrations = _database_and_migrations(engine)
    checks = {"database": database, "migrations": migrations}
    ready = all(value == "ok" for value in checks.values())
    response.status_code = status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE
    return Readiness(status="ready" if ready else "not_ready", checks=checks)
