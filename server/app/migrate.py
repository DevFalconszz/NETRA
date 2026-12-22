"""Aplica as migrações em processo (sem subprocesso), inclusive dentro de um executável empacotado."""

import shutil
from datetime import datetime, timezone
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from app.core.config import get_settings
from app.paths import resource_dir


def upgrade(url: str | None = None) -> None:
    config = Config()
    config.set_main_option("script_location", str(resource_dir() / "migrations"))
    config.set_main_option("sqlalchemy.url", (url or get_settings().database_url).replace("%", "%%"))
    command.upgrade(config, "head")


def _config(url: str) -> Config:
    config = Config()
    config.set_main_option("script_location", str(resource_dir() / "migrations"))
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return config


def pending(url: str) -> tuple[str | None, str]:
    """(revisão atual do banco ou ``None``, revisão mais nova do código)."""
    head = ScriptDirectory.from_config(_config(url)).get_current_head()
    target = make_url(url)
    if target.get_backend_name() == "sqlite" and target.database and not Path(target.database).exists():
        return None, head   # instalação nova: nada a atualizar (e não cria o arquivo só para consultar)
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            return MigrationContext.configure(connection).get_current_revision(), head
    finally:
        engine.dispose()


def upgrade_with_backup(url: str, database: Path, backups: Path) -> Path | None:
    """Atualização segura ao iniciar uma versão nova: se houver migração pendente em um banco existente, guarda uma cópia
    ``netra-antes-<revisão>-<data>.db`` e só então migra. Devolve o caminho da cópia (ou ``None`` se nada foi necessário)."""
    current, head = pending(url)
    copy = None
    if current is not None and current != head and database.is_file():
        backups.mkdir(parents=True, exist_ok=True, mode=0o700)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        copy = backups / f"netra-antes-{current}-{stamp}.db"
        shutil.copy2(database, copy)
        copy.chmod(0o600)
    upgrade(url)
    return copy
