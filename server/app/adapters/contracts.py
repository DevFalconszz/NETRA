"""Interface e modelos canônicos dos adaptadores, sem acesso a equipamento.

IDs e campos seguem o contrato OpenAPI v0; implementações devem normalizar os
dados antes de retorná-los e respeitar o timeout de cada chamada.
"""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from enum import Enum
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.metric_definitions import METRIC_UNITS, PERCENT_METRICS
from app.models import (
    AssetSource,
    AssetStatus,
    AssetType,
    IncidentSeverity,
    IncidentStatus,
    InterfaceStatus,
    MetricName,
    MetricUnit,
    Protocol,
    ServiceState,
)


class CanonicalModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Interface(CanonicalModel):
    id: UUID
    asset_id: UUID
    name: str = Field(min_length=1, max_length=64)
    status: InterfaceStatus
    mac: str | None = None
    ip_address: str | None = None
    prefix: int | None = Field(default=None, ge=0, le=128)
    vlan_id: int | None = Field(default=None, ge=1, le=4094)


class Service(CanonicalModel):
    id: UUID
    asset_id: UUID
    name: str = Field(min_length=1, max_length=64)
    protocol: Protocol
    port: int | None = Field(default=None, ge=0, le=65535)
    state: ServiceState


class Asset(CanonicalModel):
    id: UUID
    site_id: UUID
    name: str = Field(min_length=1, max_length=120)
    type: AssetType
    status: AssetStatus
    source: AssetSource
    created_at: AwareDatetime
    updated_at: AwareDatetime
    vendor: str | None = None
    model: str | None = None
    last_seen_at: AwareDatetime | None = None
    interfaces: tuple[Interface, ...] = ()
    services: tuple[Service, ...] = ()


class MetricSample(CanonicalModel):
    id: UUID
    asset_id: UUID
    metric: MetricName
    value: float = Field(allow_inf_nan=False)
    unit: MetricUnit
    captured_at: AwareDatetime

    @field_validator("value", mode="before")
    @classmethod
    def numeric_value(cls, value):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Valor de métrica deve ser numérico.")
        return value

    @field_validator("captured_at")
    @classmethod
    def utc_capture(cls, value: datetime) -> datetime:
        return value.astimezone(timezone.utc)

    @model_validator(mode="after")
    def canonical_metric(self):
        if self.unit != METRIC_UNITS[self.metric] or self.value < 0:
            raise ValueError("Métrica ou unidade canônica inválida.")
        if self.metric in PERCENT_METRICS and self.value > 100:
            raise ValueError("Percentual fora da faixa canônica.")
        return self


class Incident(CanonicalModel):
    id: UUID
    site_id: UUID
    asset_id: UUID | None = None
    severity: IncidentSeverity
    status: IncidentStatus
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    opened_at: AwareDatetime
    acknowledged_at: AwareDatetime | None = None
    resolved_at: AwareDatetime | None = None


class AdapterHealth(str, Enum):
    ok = "ok"
    degraded = "degraded"
    unavailable = "unavailable"
    unknown = "unknown"


class AdapterCapabilities(CanonicalModel):
    assets: bool = False
    metrics: bool = False
    incidents: bool = False


class AdapterError(Exception):
    """Erro seguro: não recebe nem expõe resposta bruta ou credencial."""

    code: str = "adapter_error"
    message: str = "Falha no adaptador."

    def __init__(self) -> None:
        super().__init__(self.message)


class AdapterUnavailable(AdapterError):
    code, message = "unavailable", "Fonte indisponível."


class AdapterAuthError(AdapterError):
    code, message = "auth", "Autenticação da fonte falhou."


class AdapterTimeout(AdapterError):
    code, message = "timeout", "Tempo de leitura da fonte esgotado."


class AdapterDataError(AdapterError):
    code, message = "data", "Dados da fonte inválidos."


class AdapterUnsupported(AdapterError):
    code, message = "unsupported", "Operação não suportada."


class ReadOnlyAdapter(ABC):
    """Contrato: nenhuma operação altera estado de equipamentos.

    `timeout_seconds` é obrigatório e positivo; a implementação deve aplicá-lo
    à E/S. Timeout, retry e isolamento centralizados pertencem a ADP-08.
    Intervalos de métricas são UTC, inclusivos e exigem since <= until.
    """

    @abstractmethod
    def health(self, *, timeout_seconds: float) -> AdapterHealth: ...

    @abstractmethod
    def capabilities(self, *, timeout_seconds: float) -> AdapterCapabilities: ...

    @abstractmethod
    def list_assets(self, *, timeout_seconds: float) -> list[Asset]: ...

    @abstractmethod
    def get_asset(self, asset_id: UUID, *, timeout_seconds: float) -> Asset | None: ...

    @abstractmethod
    def read_metrics(self, asset_id: UUID, since: datetime, until: datetime, *, timeout_seconds: float) -> list[MetricSample]: ...

    @abstractmethod
    def list_incidents(self, *, timeout_seconds: float) -> list[Incident]: ...
