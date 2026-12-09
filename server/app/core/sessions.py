"""Operações internas de sessão; não disponibiliza endpoints de login."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.credentials import generate_token, hash_token
from app.models import (
    AuditAction,
    AuditEvent,
    AuditResult,
    AuthSession,
    ConsumedRefreshToken,
    User,
)

ACCESS_TTL = timedelta(minutes=15)
REFRESH_TTL = timedelta(days=30)


@dataclass(frozen=True, repr=False)
class TokenPair:
    access_token: str
    refresh_token: str


def _now() -> datetime:
    # SQLite armazena DateTime sem fuso; toda comparação é feita em UTC.
    return datetime.now(timezone.utc).replace(tzinfo=None)


def create_session(db: Session, user: User) -> TokenPair:
    if user.disabled_at is not None:
        raise ValueError("Usuário desativado.")
    now = _now()
    pair = TokenPair(generate_token(), generate_token())
    db.add(AuthSession(user_id=user.id, access_hash=hash_token(pair.access_token),
                       refresh_hash=hash_token(pair.refresh_token), access_expires_at=now + ACCESS_TTL,
                       refresh_expires_at=now + REFRESH_TTL, created_at=now))
    db.commit()
    return pair


def get_user_for_access(db: Session, token: str) -> User | None:
    now = _now()
    return db.execute(
        select(User).join(AuthSession, AuthSession.user_id == User.id).where(
            AuthSession.access_hash == hash_token(token), AuthSession.revoked_at.is_(None),
            AuthSession.access_expires_at > now, User.disabled_at.is_(None),
        )
    ).scalar_one_or_none()


def rotate_refresh(db: Session, token: str, *, audit_trace_id: str | None = None) -> TokenPair | None:
    """Rotação atômica; reuso de hash consumido revoga a sessão inteira."""
    now = _now()
    old_hash = hash_token(token)
    pair = TokenPair(generate_token(), generate_token())
    # O UPDATE condicional serializa concorrentes e impede duas rotações válidas.
    result = db.execute(
        update(AuthSession).where(
            AuthSession.refresh_hash == old_hash, AuthSession.revoked_at.is_(None),
            AuthSession.refresh_expires_at > now,
            AuthSession.user_id.in_(select(User.id).where(User.disabled_at.is_(None))),
        ).values(access_hash=hash_token(pair.access_token), refresh_hash=hash_token(pair.refresh_token),
                 access_expires_at=now + ACCESS_TTL, refresh_expires_at=now + REFRESH_TTL)
    )
    if result.rowcount == 1:
        session_id, user_id = db.execute(
            select(AuthSession.id, AuthSession.user_id).where(
                AuthSession.refresh_hash == hash_token(pair.refresh_token))
        ).one()
        db.add(ConsumedRefreshToken(token_hash=old_hash, session_id=session_id, consumed_at=now))
        if audit_trace_id is not None:
            # O contrato não tem ação `refresh`; a continuação da sessão é
            # registrada como `login` com `resource_type` distinto.
            db.add(AuditEvent(actor_id=user_id, action=AuditAction.login, resource_type="session_refresh",
                              result=AuditResult.success, trace_id=audit_trace_id))
        db.commit()
        return pair
    consumed = db.get(ConsumedRefreshToken, old_hash)
    actor_id = None
    if consumed is not None:
        actor_id = db.scalar(select(AuthSession.user_id).where(AuthSession.id == consumed.session_id))
        db.execute(update(AuthSession).where(AuthSession.id == consumed.session_id,
                                              AuthSession.revoked_at.is_(None)).values(revoked_at=now))
    if audit_trace_id is not None:
        db.add(AuditEvent(actor_id=actor_id, action=AuditAction.login, resource_type="session_refresh",
                          result=AuditResult.denied, trace_id=audit_trace_id))
    db.commit()
    return None


def revoke_access(db: Session, token: str, *, audit_trace_id: str | None = None) -> bool:
    result = db.execute(update(AuthSession).where(
        AuthSession.access_hash == hash_token(token), AuthSession.revoked_at.is_(None),
        AuthSession.access_expires_at > _now(),
    ).values(revoked_at=_now()).returning(AuthSession.user_id))
    actor_id = result.scalar_one_or_none()
    if audit_trace_id is not None:
        db.add(AuditEvent(actor_id=actor_id, action=AuditAction.logout, resource_type="session",
                          result=AuditResult.success if actor_id is not None else AuditResult.denied,
                          trace_id=audit_trace_id))
    db.commit()
    return actor_id is not None
