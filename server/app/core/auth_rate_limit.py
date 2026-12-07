"""Limite de tentativas persistente para o Core single-node SQLite.

Contabiliza todas as tentativas, inclusive as bem-sucedidas. Não interpreta
headers de proxy: a origem deve ser resolvida por uma camada confiável.
"""

import hashlib
import time
from dataclasses import dataclass

from sqlalchemy import delete
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from app.models import AuthRateBucket

WINDOW_SECONDS = 300


@dataclass(frozen=True)
class RateDecision:
    allowed: bool
    retry_after: int


def _key(namespace: str, value: str) -> str:
    # Hash evita armazenamento direto, mas não anonimiza nomes ou IPs previsíveis.
    return hashlib.sha256(f"{namespace}\0{value}".encode("utf-8")).hexdigest()


def check_auth_limit(db: Session, *, action: str, peer: str, username: str | None = None,
                     now: int | None = None) -> RateDecision:
    """Incrementa contadores atomicamente; lança erro para backends não suportados."""
    if db.get_bind().dialect.name != "sqlite":
        raise RuntimeError("Limitador de autenticação requer SQLite neste estágio.")
    if action not in {"login", "refresh"} or not peer:
        raise ValueError("Identidade de origem ou ação inválida.")
    if action == "login" and (not username or not username.strip()):
        raise ValueError("Login exige identidade de usuário.")
    current = int(time.time()) if now is None else now
    window = current - current % WINDOW_SECONDS
    subjects = [(f"{action}:peer", peer, 30)]
    if username is not None:
        subjects.append((f"{action}:user", username.strip().casefold(), 10))

    # Primeira escrita serializa atualizações concorrentes no SQLite; tudo em
    # uma transação. Contadores são mantidos mesmo quando o pedido é bloqueado.
    db.execute(delete(AuthRateBucket).where(AuthRateBucket.window_start < window - WINDOW_SECONDS))
    allowed = True
    for namespace, value, limit in subjects:
        stmt = insert(AuthRateBucket).values(bucket_key=_key(namespace, value), window_start=window, attempts=1)
        stmt = stmt.on_conflict_do_update(
            index_elements=[AuthRateBucket.bucket_key, AuthRateBucket.window_start],
            set_={"attempts": AuthRateBucket.attempts + 1},
        ).returning(AuthRateBucket.attempts)
        attempts = db.execute(stmt).scalar_one()
        allowed = allowed and attempts <= limit
    db.commit()
    return RateDecision(allowed, 0 if allowed else window + WINDOW_SECONDS - current)
