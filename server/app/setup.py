"""Assistente local de primeiro uso: banco, certificado e administrador.

Ordem pensada para interrupções: migrar (idempotente) → certificado (só se ausente) → administrador
(atômico, por último). Reexecutar nunca recria o certificado nem pede novo administrador. Não há
endpoint HTTP de provisionamento: o assistente só roda no terminal do computador do Core.
"""

import argparse
import os
import ssl
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.models import InstallationSetup
from app.setup_admin import provision_first_admin
from app.tls_setup import CERT_NAME, KEY_NAME, fingerprint, generate, show

SERVER_DIR = Path(__file__).resolve().parents[1]


@dataclass
class SetupReport:
    certificate_created: bool
    fingerprint: str
    admin_created: bool
    already_initialized: bool


def _protect_database(database: Engine) -> None:
    """Diretório 0700 e arquivo 0600 (POSIX); no Windows, proteja a pasta com ACL."""
    path = database.url.database
    if database.dialect.name != "sqlite" or not path or path == ":memory:":
        return
    file = Path(path)
    file.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name == "posix":
        if file.parent.stat().st_mode & 0o077:
            raise PermissionError(f"Diretório do banco deve ser privado (0700): {file.parent}")
        if file.exists():
            file.chmod(0o600)


def _initialized(database: Engine) -> bool:
    with Session(database) as session:
        return session.get(InstallationSetup, 1) is not None


def run_setup(*, tls_dir: Path, names: list[str], database: Engine, migrate: Callable[[], None],
              ask_admin: Callable[[], tuple[str, str]]) -> SetupReport:
    if database.dialect.name != "sqlite":
        raise ValueError("O assistente suporta apenas SQLite nesta versão.")
    key, cert = tls_dir / KEY_NAME, tls_dir / CERT_NAME
    if key.exists() != cert.exists():
        raise FileExistsError("Certificado incompleto em %s: remova ou restaure o par (chave e certificado)." % tls_dir)
    _protect_database(database)
    migrate()
    _protect_database(database)
    initialized = _initialized(database)
    if initialized and not cert.exists():
        raise FileNotFoundError("Identidade TLS ausente em instalação inicializada; restaure a chave e o certificado do backup.")
    created = not cert.exists()
    certificate = generate(tls_dir, names) if created else show(tls_dir)
    # Verifica que o certificado exibido corresponde à chave que o servidor usará.
    ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(cert, key)
    if initialized:
        return SetupReport(created, fingerprint(certificate), admin_created=False, already_initialized=True)
    username, password = ask_admin()
    provision_first_admin(database, username, password)
    return SetupReport(created, fingerprint(certificate), admin_created=True, already_initialized=False)


def _migrate_with_alembic() -> None:
    # Preserve o diretório corrente: URLs SQLite relativas e .env devem apontar ao mesmo banco.
    subprocess.run([sys.executable, "-m", "alembic", "-c", str(SERVER_DIR / "alembic.ini"), "upgrade", "head"], check=True,
                   stdout=subprocess.DEVNULL)


def _ask_admin_interactively() -> tuple[str, str]:
    import getpass

    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError("Criar o administrador requer terminal local interativo.")
    username = input("Usuário administrador: ").strip()
    password = getpass.getpass("Senha (mínimo 12 caracteres): ")
    if password != getpass.getpass("Confirme a senha: "):
        raise ValueError("As senhas não coincidem.")
    return username, password


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Primeiro uso do NETRA Core: banco, certificado e administrador.")
    parser.add_argument("--tls-dir", type=Path, required=True)
    parser.add_argument("--name", action="append", default=[], help="Nome DNS ou IP do Core (obrigatório na primeira execução).")
    args = parser.parse_args(argv)
    from app.db import engine

    try:
        report = run_setup(tls_dir=args.tls_dir, names=args.name, database=engine,
                           migrate=_migrate_with_alembic, ask_admin=_ask_admin_interactively)
    except (OSError, ValueError, EOFError, KeyboardInterrupt, subprocess.CalledProcessError) as error:
        print(f"Configuração não concluída: {error}", file=sys.stderr)
        return 1
    print("Impressão digital da chave do Core (confira no app antes de confirmar):")
    print(report.fingerprint)
    if report.already_initialized:
        print("Esta instalação já estava inicializada; nada foi alterado além de verificar banco e certificado.")
    else:
        print("Administrador inicial criado. O provisionamento está encerrado.")
    print(f"Inicie com: python -m app.serve --tls-dir {args.tls_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
