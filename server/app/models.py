"""Modelos SQLAlchemy do MVP.

Espelham `docs/architecture/DATA-MODEL.md` e os schemas de `contracts/openapi.yaml`.
Nenhum campo armazena segredo de equipamento; tokens são guardados apenas como hash.
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return str(uuid.uuid4())


def enum_column(enum_cls: type[enum.Enum], name: str) -> Enum:
    """Enum em VARCHAR com CHECK, portável entre SQLite e PostgreSQL."""
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        validate_strings=True,
    )


class AssetType(str, enum.Enum):
    firewall = "firewall"
    switch = "switch"
    access_point = "access_point"
    server = "server"
    service = "service"
    unknown = "unknown"


class AssetStatus(str, enum.Enum):
    healthy = "healthy"
    degraded = "degraded"
    down = "down"
    unknown = "unknown"


class AssetSource(str, enum.Enum):
    mock = "mock"
    pfsense = "pfsense"
    unifi = "unifi"


class InterfaceStatus(str, enum.Enum):
    up = "up"
    down = "down"
    unknown = "unknown"


class Protocol(str, enum.Enum):
    tcp = "tcp"
    udp = "udp"
    icmp = "icmp"
    other = "other"


class ServiceState(str, enum.Enum):
    running = "running"
    stopped = "stopped"
    unknown = "unknown"


class MetricName(str, enum.Enum):
    cpu = "cpu"
    memory = "memory"
    uptime = "uptime"
    latency = "latency"
    packet_loss = "packet_loss"


class MetricUnit(str, enum.Enum):
    percent = "percent"
    seconds = "seconds"
    milliseconds = "milliseconds"
    bytes = "bytes"


class IncidentSeverity(str, enum.Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"


class IncidentStatus(str, enum.Enum):
    open = "open"
    acknowledged = "acknowledged"
    resolved = "resolved"


class IncidentEventType(str, enum.Enum):
    opened = "opened"
    acknowledged = "acknowledged"
    resolved = "resolved"
    note = "note"


class UserRole(str, enum.Enum):
    admin = "admin"
    viewer = "viewer"


class AuditAction(str, enum.Enum):
    read = "read"
    login = "login"
    logout = "logout"
    config_change = "config_change"


class AuditResult(str, enum.Enum):
    success = "success"
    denied = "denied"
    error = "error"


class Site(Base):
    __tablename__ = "site"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    assets: Mapped[list[Asset]] = relationship(back_populates="site")
    incidents: Mapped[list[Incident]] = relationship(back_populates="site")


class Asset(Base):
    __tablename__ = "asset"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    site_id: Mapped[str] = mapped_column(ForeignKey("site.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    type: Mapped[AssetType] = mapped_column(enum_column(AssetType, "asset_type"), nullable=False)
    vendor: Mapped[str | None] = mapped_column(String(80))
    model: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[AssetStatus] = mapped_column(enum_column(AssetStatus, "asset_status"), default=AssetStatus.unknown, nullable=False)
    source: Mapped[AssetSource] = mapped_column(enum_column(AssetSource, "asset_source"), nullable=False)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    site: Mapped[Site] = relationship(back_populates="assets")
    interfaces: Mapped[list[Interface]] = relationship(back_populates="asset", cascade="all, delete-orphan")
    services: Mapped[list[Service]] = relationship(back_populates="asset", cascade="all, delete-orphan")
    metrics: Mapped[list[MetricSample]] = relationship(back_populates="asset", cascade="all, delete-orphan")
    incidents: Mapped[list[Incident]] = relationship(back_populates="asset")

    __table_args__ = (
        Index("ix_asset_site_status", "site_id", "status"),
        Index("ix_asset_name", "name"),
    )


class Interface(Base):
    __tablename__ = "interface"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    asset_id: Mapped[str] = mapped_column(ForeignKey("asset.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    mac: Mapped[str | None] = mapped_column(String(17))
    ip_address: Mapped[str | None] = mapped_column(String(45))
    prefix: Mapped[int | None] = mapped_column(Integer)
    vlan_id: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[InterfaceStatus] = mapped_column(enum_column(InterfaceStatus, "interface_status"), default=InterfaceStatus.unknown, nullable=False)

    asset: Mapped[Asset] = relationship(back_populates="interfaces")


class Service(Base):
    __tablename__ = "service"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    asset_id: Mapped[str] = mapped_column(ForeignKey("asset.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    protocol: Mapped[Protocol] = mapped_column(enum_column(Protocol, "service_protocol"), nullable=False)
    port: Mapped[int | None] = mapped_column(Integer)
    state: Mapped[ServiceState] = mapped_column(enum_column(ServiceState, "service_state"), default=ServiceState.unknown, nullable=False)

    asset: Mapped[Asset] = relationship(back_populates="services")


class MetricSample(Base):
    __tablename__ = "metric_sample"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    asset_id: Mapped[str] = mapped_column(ForeignKey("asset.id"), nullable=False)
    metric: Mapped[MetricName] = mapped_column(enum_column(MetricName, "metric_name"), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[MetricUnit] = mapped_column(enum_column(MetricUnit, "metric_unit"), nullable=False)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    asset: Mapped[Asset] = relationship(back_populates="metrics")

    __table_args__ = (
        Index("ix_metric_sample_asset_metric_time", "asset_id", "metric", "captured_at"),
    )


class Incident(Base):
    __tablename__ = "incident"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    site_id: Mapped[str] = mapped_column(ForeignKey("site.id"), nullable=False)
    asset_id: Mapped[str | None] = mapped_column(ForeignKey("asset.id"))
    severity: Mapped[IncidentSeverity] = mapped_column(enum_column(IncidentSeverity, "incident_severity"), nullable=False)
    status: Mapped[IncidentStatus] = mapped_column(enum_column(IncidentStatus, "incident_status"), default=IncidentStatus.open, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    site: Mapped[Site] = relationship(back_populates="incidents")
    asset: Mapped[Asset | None] = relationship(back_populates="incidents")
    events: Mapped[list[IncidentEvent]] = relationship(back_populates="incident", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_incident_status_severity_open", "status", "severity", "opened_at"),
    )


class IncidentEvent(Base):
    __tablename__ = "incident_event"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    incident_id: Mapped[str] = mapped_column(ForeignKey("incident.id"), nullable=False)
    type: Mapped[IncidentEventType] = mapped_column(enum_column(IncidentEventType, "incident_event_type"), nullable=False)
    message: Mapped[str] = mapped_column(String(1000), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    incident: Mapped[Incident] = relationship(back_populates="events")

    __table_args__ = (
        Index("ix_incident_event_incident_time", "incident_id", "created_at"),
    )


class User(Base):
    __tablename__ = "user"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    username: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(enum_column(UserRole, "user_role"), default=UserRole.viewer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    disabled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    sessions: Mapped[list[AuthSession]] = relationship(back_populates="user")


class AuthSession(Base):
    __tablename__ = "session"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("user.id"), nullable=False)
    access_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    refresh_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    access_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    refresh_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    device_label: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(back_populates="sessions")


class ConsumedRefreshToken(Base):
    """Hash de refresh já utilizado, associado à sessão para detectar reuso."""

    __tablename__ = "consumed_refresh_token"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("session.id"), nullable=False, index=True)
    consumed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class AuthRateBucket(Base):
    """Contador por identidade pseudonimizada e janela de tempo."""

    __tablename__ = "auth_rate_bucket"

    bucket_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    window_start: Mapped[int] = mapped_column(Integer, primary_key=True)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False)


class InstallationSetup(Base):
    """Marcador persistente do primeiro provisionamento da instalação."""

    __tablename__ = "installation_setup"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AuditEvent(Base):
    __tablename__ = "audit_event"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("user.id"))
    action: Mapped[AuditAction] = mapped_column(enum_column(AuditAction, "audit_action"), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(64))
    result: Mapped[AuditResult] = mapped_column(enum_column(AuditResult, "audit_result"), nullable=False)
    trace_id: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (
        Index("ix_audit_event_actor_time", "actor_id", "created_at"),
    )


class ActionExecution(Base):
    """Trilha de cada ação executada (ou negada/falha) em equipamentos; nunca guarda senha, chave ou corpo."""

    __tablename__ = "action_execution"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("user.id"))
    action_id: Mapped[str] = mapped_column(String(64), nullable=False)
    target_id: Mapped[str | None] = mapped_column(String(64))
    target_label: Mapped[str] = mapped_column(String(160), nullable=False)
    # executing → sent → verified | unverified; ou failed
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    detail: Mapped[str | None] = mapped_column(String(240))
    idempotency_key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    trace_id: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (Index("ix_action_execution_target_time", "action_id", "target_id", "created_at"),)
