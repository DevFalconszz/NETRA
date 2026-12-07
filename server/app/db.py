"""Conexão e sessão do banco do NETRA Core.

SQLite no MVP, com SQLAlchemy 2.x e migrações Alembic. O caminho é lido de
`NETRA_DATABASE_URL` (padrão: `sqlite:///./data/netra.db`).
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base declarativa de todos os modelos."""


def _connect_args(url: str) -> dict[str, object]:
    """SQLite exige `check_same_thread=False` para uso com FastAPI."""
    if url.startswith("sqlite"):
        return {"check_same_thread": False}
    return {}


engine = create_engine(get_settings().database_url, connect_args=_connect_args(get_settings().database_url))
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)


def get_engine() -> Engine:
    """Dependência FastAPI; testes substituem por um engine temporário."""
    return engine


def get_db() -> Generator[Session, None, None]:
    """Dependência de sessão por requisição."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
