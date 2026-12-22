"""Aplica as migrações em processo (sem subprocesso), inclusive dentro de um executável empacotado."""

from alembic import command
from alembic.config import Config

from app.core.config import get_settings
from app.paths import resource_dir


def upgrade(url: str | None = None) -> None:
    config = Config()
    config.set_main_option("script_location", str(resource_dir() / "migrations"))
    config.set_main_option("sqlalchemy.url", (url or get_settings().database_url).replace("%", "%%"))
    command.upgrade(config, "head")
