"""Endpoints experimentais de sessão; não expor publicamente."""

from fastapi import APIRouter, Depends, Header, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.errors import ApiError, error_response
from app.core.auth_rate_limit import check_auth_limit
from app.core.credentials import hash_password, verify_password
from app.core.logging import trace_id_var
from app.core.sessions import create_session, revoke_access, rotate_refresh
from app.db import get_db
from app.models import AuditAction, AuditEvent, AuditResult, User

router = APIRouter(prefix="/auth", tags=["Auth"])
_dummy_hash = hash_password("credencial-sintetica-invalida")


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=256, repr=False)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=512, repr=False)


class TokenResponse(BaseModel):
    access_token: str = Field(repr=False)
    refresh_token: str = Field(repr=False)
    token_type: str = "Bearer"
    expires_in: int = 900
    refresh_expires_in: int = 2592000


def _limit(request: Request, db: Session, action: str, username: str | None = None):
    # Somente o endereço direto: cabeçalhos de proxy não são confiáveis por padrão.
    peer = request.client.host if request.client else "unknown"
    decision = check_auth_limit(db, action=action, peer=peer, username=username)
    if not decision.allowed:
        response = error_response(429, "rate_limited", "Muitas tentativas. Tente novamente depois.",
                                  {"retry_after_seconds": decision.retry_after})
        response.headers["Retry-After"] = str(decision.retry_after)
        return response
    return None


@router.post("/login", response_model=TokenResponse, responses={401: {"description": "Credenciais inválidas"}, 429: {"description": "Limite excedido"}})
def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    username = body.username.strip()
    # Nomes só de espaços recebem resposta genérica, sem contornar o limitador.
    limited = _limit(request, db, "login", username or "<vazio>")
    if limited is not None:
        db.add(AuditEvent(action=AuditAction.login, resource_type="session", result=AuditResult.denied,
                          trace_id=trace_id_var.get()))
        db.commit()
        return limited
    user = db.execute(select(User).where(User.username == username)).scalar_one_or_none()
    valid = verify_password(body.password, user.password_hash if user else _dummy_hash)
    if not valid or user is None or user.disabled_at is not None:
        # Não registrar nome tentado, senha, token, IP ou payload.
        db.add(AuditEvent(action=AuditAction.login, resource_type="session", result=AuditResult.denied,
                          trace_id=trace_id_var.get()))
        db.commit()
        raise ApiError(401, "unauthorized", "Credenciais inválidas.")
    # A sessão e seu evento são persistidos no mesmo commit por create_session.
    db.add(AuditEvent(actor_id=user.id, action=AuditAction.login, resource_type="session",
                      result=AuditResult.success, trace_id=trace_id_var.get()))
    pair = create_session(db, user)
    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(access_token=pair.access_token, refresh_token=pair.refresh_token)


@router.post("/refresh", response_model=TokenResponse, responses={401: {"description": "Sessão inválida"}, 429: {"description": "Limite excedido"}})
def refresh(body: RefreshRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    limited = _limit(request, db, "refresh")
    if limited is not None:
        db.add(AuditEvent(action=AuditAction.login, resource_type="session_refresh", result=AuditResult.denied,
                          trace_id=trace_id_var.get()))
        db.commit()
        return limited
    pair = rotate_refresh(db, body.refresh_token, audit_trace_id=trace_id_var.get())
    if pair is None:
        raise ApiError(401, "unauthorized", "Sessão inválida.")
    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(access_token=pair.access_token, refresh_token=pair.refresh_token)


@router.post("/logout", status_code=204, responses={401: {"description": "Sessão inválida"}})
def logout(authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> Response:
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token or len(token) > 512:
        db.add(AuditEvent(action=AuditAction.logout, resource_type="session", result=AuditResult.denied,
                          trace_id=trace_id_var.get()))
        db.commit()
        raise ApiError(401, "unauthorized", "Sessão inválida.")
    if not revoke_access(db, token, audit_trace_id=trace_id_var.get()):
        raise ApiError(401, "unauthorized", "Sessão inválida.")
    return Response(status_code=204, headers={"Cache-Control": "no-store"})
