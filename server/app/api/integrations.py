"""Leitura de pfSense e UniFi pelo Core (somente leitura). O app só recebe o resultado já pronto.

Modelos de resposta explícitos: nada além dos campos declarados sai do Core (sem credenciais, URLs internas ou MAC).
"""

from datetime import datetime
from enum import Enum
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.authorization import require_scope
from app.core.config import get_settings
from app.core.logging import trace_id_var
from app.db import get_db
from app.integrations.service import IntegrationService
from app.integrations.vault import CredentialVault
from app.models import AuditAction, AuditEvent, AuditResult, User

router = APIRouter(prefix="/integrations", tags=["Integrations"])
_UNAUTH = {401: {"description": "Não autenticado"}, 403: {"description": "Sem permissão"}}


class IntegrationState(str, Enum):
    connected = "connected"
    not_configured = "not_configured"
    credential_rejected = "credential_rejected"
    identity_changed = "identity_changed"
    unsupported_version = "unsupported_version"
    unreachable = "unreachable"
    bad_response = "bad_response"
    vault_error = "vault_error"


class IntegrationStatus(BaseModel):
    name: Literal["unifi", "pfsense"]
    state: IntegrationState
    version: str | None
    checked_at: datetime


class IntegrationStatusList(BaseModel):
    data: list[IntegrationStatus]


class Gateway(BaseModel):
    name: str
    status: Literal["online", "down", "degraded", "unknown"]
    latency_ms: float | None
    loss_percent: float | None
    jitter_ms: float | None


class LinkStatus(BaseModel):
    state: IntegrationState
    overall: Literal["ok", "degraded", "down", "unknown"]
    gateways: list[Gateway]
    retrieved_at: datetime


class PfSystem(BaseModel):
    platform: str | None
    cpu_percent: float | None
    load_average: float | None
    memory_percent: float | None
    disk_percent: float | None
    temperature_c: float | None
    uptime_seconds: float | None


class PfInterface(BaseModel):
    name: str
    status: Literal["up", "down"]
    in_bytes: float | None
    out_bytes: float | None
    errors: float | None


class PfService(BaseModel):
    name: str
    enabled: bool | None
    running: bool | None


class PfSenseOverview(BaseModel):
    system: PfSystem
    gateways: list[Gateway]
    interfaces: list[PfInterface]
    services: list[PfService]
    retrieved_at: datetime


class PfSenseResponse(BaseModel):
    state: IntegrationState
    version: str | None
    retrieved_at: datetime
    data: PfSenseOverview | None


class UnifiDevice(BaseModel):
    id: str | None
    name: str
    model: str | None
    state: Literal["online", "offline", "other", "unknown"]
    firmware: str | None
    firmware_updatable: bool | None
    uptime_seconds: float | None
    cpu_percent: float | None
    memory_percent: float | None


class UnifiClientCounts(BaseModel):
    total: int
    wired: int
    wireless: int
    other: int


class UnifiOverview(BaseModel):
    site_name: str
    devices: list[UnifiDevice]
    devices_total: int
    clients: UnifiClientCounts
    retrieved_at: datetime


class UnifiResponse(BaseModel):
    state: IntegrationState
    version: str | None
    retrieved_at: datetime
    data: UnifiOverview | None


class UnifiClient(BaseModel):
    name: str
    type: Literal["wired", "wireless", "other"]
    ip_address: str | None
    connected_at: str | None
    uplink: str | None


class UnifiClientsResponse(BaseModel):
    state: IntegrationState
    version: str | None
    retrieved_at: datetime
    data: list[UnifiClient] | None


@lru_cache
def get_integration_service() -> IntegrationService:
    settings = get_settings()
    return IntegrationService(CredentialVault(Path(settings.integrations_dir)), timeout=settings.integrations_timeout_seconds,
                              cache_seconds=settings.integrations_cache_seconds)


def _audit(db: Session, user: User, resource_id: str) -> None:
    db.add(AuditEvent(actor_id=user.id, action=AuditAction.read, resource_type="integration", resource_id=resource_id,
                      result=AuditResult.success, trace_id=trace_id_var.get()))
    db.commit()


@router.get("", response_model=IntegrationStatusList, responses=_UNAUTH)
def list_integrations(user: User = Depends(require_scope("integrations:read")), db: Session = Depends(get_db),
                      service: IntegrationService = Depends(get_integration_service)) -> IntegrationStatusList:
    rows = service.states(core_api_only=True)
    _audit(db, user, "all")
    return IntegrationStatusList(data=[IntegrationStatus(name=r["name"], state=r["state"], version=r["version"],
                                                         checked_at=r["checked_at"]) for r in rows])


@router.get("/link", response_model=LinkStatus, responses=_UNAUTH)
def link(user: User = Depends(require_scope("integrations:read")), db: Session = Depends(get_db),
         service: IntegrationService = Depends(get_integration_service)) -> LinkStatus:
    result = service.link()
    _audit(db, user, "link")
    return LinkStatus(**result)


@router.get("/pfsense", response_model=PfSenseResponse, responses=_UNAUTH)
def pfsense(user: User = Depends(require_scope("integrations:read")), db: Session = Depends(get_db),
            service: IntegrationService = Depends(get_integration_service)) -> PfSenseResponse:
    result = service.overview("pfsense")
    _audit(db, user, "pfsense")
    return PfSenseResponse(state=result["state"], version=result["version"], retrieved_at=result["retrieved_at"], data=result["data"])


@router.get("/unifi", response_model=UnifiResponse, responses=_UNAUTH)
def unifi(user: User = Depends(require_scope("integrations:read")), db: Session = Depends(get_db),
          service: IntegrationService = Depends(get_integration_service)) -> UnifiResponse:
    result = service.overview("unifi")
    data = result["data"]
    overview = None if data is None else UnifiOverview(
        site_name=data["site"]["name"], devices=data["devices"], devices_total=data["devices_total"],
        clients=data["clients"], retrieved_at=data["retrieved_at"])
    _audit(db, user, "unifi")
    return UnifiResponse(state=result["state"], version=result["version"], retrieved_at=result["retrieved_at"], data=overview)


@router.get("/unifi/clients", response_model=UnifiClientsResponse, responses=_UNAUTH)
def unifi_clients(user: User = Depends(require_scope("clients:read")), db: Session = Depends(get_db),
                  service: IntegrationService = Depends(get_integration_service)) -> UnifiClientsResponse:
    result = service.clients()
    _audit(db, user, "unifi-clients")
    return UnifiClientsResponse(state=result["state"], version=result["version"], retrieved_at=result["retrieved_at"], data=result["data"])
