"""Configuração do NETRA Core por ambiente.

Defaults são seguros para desenvolvimento local. Nenhum segredo real deve
ser versionado; use variáveis de ambiente ou um `.env` local ignorado pelo Git.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuração tipada, lida de `NETRA_*` e de um `.env` opcional."""

    model_config = SettingsConfigDict(
        env_prefix="NETRA_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: str = "development"
    version: str = "0.1.0"
    api_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./data/netra.db"
    log_level: str = "INFO"
    audit_retention_days: int = Field(default=90, ge=30, le=3650)
    # Integrações (pfSense, UniFi): credenciais cifradas e leitura periódica com cache curto.
    integrations_dir: str = "./data/integrations"
    integrations_timeout_seconds: float = Field(default=6.0, ge=1, le=30)
    integrations_cache_seconds: float = Field(default=20.0, ge=0, le=300)
    # Modo de interação e ações habilitadas: arquivo local alterado só pela Central de Comando (padrão: somente leitura).
    mode_file: str = "./data/mode.json"


@lru_cache
def get_settings() -> Settings:
    """Retorna uma instância única por processo."""
    return Settings()
