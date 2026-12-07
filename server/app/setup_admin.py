"""Provisionamento local experimental. Não oferece endpoint remoto."""

import getpass
import re
import sys
from datetime import datetime, timezone

from sqlalchemy import func, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.api.health import _database_and_migrations
from app.core.credentials import hash_password
from app.db import engine
from app.models import InstallationSetup, User, UserRole

_USERNAME = re.compile(r"[a-z0-9][a-z0-9._-]{2,119}\Z")


def provision_first_admin(database: Engine, username: str, password: str) -> None:
    """Cria admin somente em instalação sem usuários; marca na mesma transação.

    A segurança depende de acesso local e permissões do arquivo SQLite. O lock
    SQLite impede duas instâncias de provisionar simultaneamente.
    """
    if database.dialect.name != "sqlite":
        raise ValueError("Provisionamento disponível apenas para SQLite.")
    if not _USERNAME.fullmatch(username):
        raise ValueError("Usuário deve ter 3–120 caracteres minúsculos: letras, números, ponto, hífen ou sublinhado.")
    if len(password) < 12 or len(password) > 256:
        raise ValueError("Senha deve ter de 12 a 256 caracteres.")
    if _database_and_migrations(database) != ("ok", "ok"):
        raise ValueError("Banco ausente ou migrações pendentes.")
    password_hash = hash_password(password)
    with Session(database) as session:
        try:
            session.execute(text("BEGIN IMMEDIATE"))
            if session.get(InstallationSetup, 1) is not None or session.scalar(select(func.count()).select_from(User)):
                raise ValueError("Provisionamento indisponível: instalação já inicializada ou contém usuários.")
            session.add(User(username=username, password_hash=password_hash, role=UserRole.admin))
            session.add(InstallationSetup(id=1, completed_at=datetime.now(timezone.utc)))
            session.commit()
        except Exception:
            session.rollback()
            raise


def main() -> int:
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Provisionamento requer terminal local interativo.", file=sys.stderr)
        return 1
    try:
        username = input("Usuário administrador: ").strip()
        password = getpass.getpass("Senha (mínimo 12 caracteres): ")
        confirmation = getpass.getpass("Confirme a senha: ")
        if password != confirmation:
            raise ValueError("As senhas não coincidem.")
        provision_first_admin(engine, username, password)
    except (ValueError, EOFError, KeyboardInterrupt) as exc:
        print(f"Provisionamento não concluído: {exc}", file=sys.stderr)
        return 1
    print("Administrador inicial criado. O provisionamento está encerrado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
