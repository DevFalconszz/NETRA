"""Ações em equipamentos (modo de interação). Escopo ``actions:execute`` (somente administrador).

O app envia o **id de uma ação do catálogo** e parâmetros validados, nunca endpoint, comando ou corpo livre. O modo
(somente leitura ou interação) e as ações habilitadas são definidos no computador do Core; esta API só os lê.
"""

from datetime import datetime
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field, StrictInt, StrictStr
from sqlalchemy.orm import Session

from app.actions.engine import ActionEngine, ActionError
from app.actions.mode import ModeStore
from app.api.errors import ApiError
from app.core.authorization import require_scope
from app.core.config import get_settings
from app.db import SessionLocal, get_db
from app.integrations.vault import CredentialVault
from app.models import User

router = APIRouter(prefix="/actions", tags=["Actions"])
_ERRORS = {400: {"description": "Pedido inválido"}, 401: {"description": "Não autenticado"}, 403: {"description": "Sem permissão, modo somente leitura ou senha incorreta"},
           404: {"description": "Não encontrado"}, 409: {"description": "Conflito ou pré-condição"}, 429: {"description": "Limite atingido"},
           502: {"description": "Equipamento indisponível"}}


class ActionInfo(BaseModel):
    id: str
    integration: str
    title: str
    tier: str
    impact: str
    params: list[str]
    cooldown_seconds: int
    hourly_limit: int
    reversal: str
    verified: bool
    unvalidated: str | None
    enabled: bool
    credential_configured: bool


class ActionsStatus(BaseModel):
    mode: str
    changed_at: str | None
    actions: list[ActionInfo]


class Check(BaseModel):
    ok: bool
    text: str


class PreviewRequest(BaseModel):
    action_id: str = Field(max_length=64)
    params: dict[str, StrictStr | StrictInt] = Field(default_factory=dict, max_length=6)


class PreviewResponse(BaseModel):
    ok: bool
    action_id: str
    title: str
    tier: str
    target_label: str
    impact: str
    reversal: str
    requires_typed_confirmation: bool
    unvalidated: str | None
    checks: list[Check]
    reasons: list[str]
    preview_id: str | None
    expires_in: int


class ExecuteRequest(BaseModel):
    preview_id: str = Field(min_length=8, max_length=64)
    password: str = Field(min_length=1, max_length=256)
    confirm_text: str | None = Field(default=None, max_length=160)
    idempotency_key: str = Field(min_length=16, max_length=64)


class ExecutionView(BaseModel):
    id: str
    action_id: str
    title: str
    target_label: str
    status: str
    detail: str | None
    created_at: datetime
    finished_at: datetime | None


class ExecutionList(BaseModel):
    data: list[ExecutionView]


@lru_cache
def get_action_engine() -> ActionEngine:
    settings = get_settings()
    return ActionEngine(CredentialVault(Path(settings.integrations_dir)), ModeStore(Path(settings.mode_file)), SessionLocal,
                        timeout=settings.integrations_timeout_seconds)


def _raise(error: ActionError):
    raise ApiError(error.status, error.code, error.message)


@router.get("/status", response_model=ActionsStatus, responses={401: _ERRORS[401], 403: _ERRORS[403]})
def actions_status(user: User = Depends(require_scope("integrations:read")),
                   engine: ActionEngine = Depends(get_action_engine)) -> ActionsStatus:
    return ActionsStatus(**engine.status())


@router.post("/preview", response_model=PreviewResponse, responses=_ERRORS)
def preview(body: PreviewRequest, user: User = Depends(require_scope("actions:execute")), db: Session = Depends(get_db),
            engine: ActionEngine = Depends(get_action_engine)) -> PreviewResponse:
    try:
        return PreviewResponse(**engine.preview(db, user, body.action_id, dict(body.params)))
    except ActionError as error:
        _raise(error)


@router.post("/execute", response_model=ExecutionView, responses=_ERRORS)
def execute(body: ExecuteRequest, user: User = Depends(require_scope("actions:execute")), db: Session = Depends(get_db),
            engine: ActionEngine = Depends(get_action_engine)) -> ExecutionView:
    try:
        return ExecutionView(**engine.execute(db, user, preview_id=body.preview_id, password=body.password,
                                              confirm_text=body.confirm_text, idempotency_key=body.idempotency_key))
    except ActionError as error:
        _raise(error)


@router.get("/executions", response_model=ExecutionList, responses={401: _ERRORS[401], 403: _ERRORS[403]})
def executions(limit: int = Query(30, ge=1, le=100), user: User = Depends(require_scope("actions:execute")),
               db: Session = Depends(get_db), engine: ActionEngine = Depends(get_action_engine)) -> ExecutionList:
    return ExecutionList(data=engine.executions(db, limit))


@router.get("/executions/{execution_id}", response_model=ExecutionView,
            responses={401: _ERRORS[401], 403: _ERRORS[403], 404: _ERRORS[404]})
def execution(execution_id: str, user: User = Depends(require_scope("actions:execute")), db: Session = Depends(get_db),
              engine: ActionEngine = Depends(get_action_engine)) -> ExecutionView:
    view = engine.execution(db, execution_id)
    if view is None:
        raise ApiError(404, "not_found", "Execução não encontrada.")
    return ExecutionView(**view)
