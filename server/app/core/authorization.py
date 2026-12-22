"""Autorização por escopos, negando desconhecidos por padrão.

Esta camada não adiciona rotas de inventário nem substitui autorização por
recurso ou auditoria, que precisam ser implementadas nas rotas futuras.
"""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.core.sessions import get_user_for_access
from app.db import get_db
from app.models import User, UserRole

_VIEWER = frozenset({"assets:read", "metrics:read", "incidents:read", "integrations:read"})
_ADMIN = _VIEWER | frozenset({"incidents:write", "audit:read", "config:read", "config:write", "sessions:revoke", "users:manage", "clients:read", "actions:execute"})
_ROLE_SCOPES = {UserRole.viewer: _VIEWER, UserRole.admin: _ADMIN}
_bearer = HTTPBearer(auto_error=False)


def role_allows(role: UserRole, scope: str) -> bool:
    return scope in _ROLE_SCOPES.get(role, frozenset())


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer" or len(credentials.credentials) > 512:
        raise ApiError(401, "unauthorized", "Autenticação necessária.")
    user = get_user_for_access(db, credentials.credentials)
    if user is None:
        raise ApiError(401, "unauthorized", "Autenticação necessária.")
    return user


def require_scope(scope: str):
    """Dependência de rota para um escopo explicitamente declarado."""
    def authorize(user: User = Depends(current_user)) -> User:
        if not role_allows(user.role, scope):
            raise ApiError(403, "forbidden", "Permissão insuficiente.")
        return user
    return authorize
