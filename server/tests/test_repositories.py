from datetime import datetime

from sqlalchemy.orm import Session

from app.models import (
    AssetStatus,
    AssetType,
    AuditAction,
    AuditEvent,
    AuditResult,
    IncidentSeverity,
    IncidentStatus,
    MetricName,
)
from app.repositories.assets import get_asset, list_assets
from app.repositories.audit import list_audit_events
from app.repositories.incidents import get_incident, list_incidents
from app.repositories.metrics import latest_by_metric, list_series
from app.seed import seed_database

FW = "11111111-1111-4111-8111-111111111111"
SW = "11111111-1111-4111-8111-111111111112"
AP = "11111111-1111-4111-8111-111111111113"
SRV = "11111111-1111-4111-8111-111111111114"


def test_list_assets_is_sorted_and_counted(session: Session) -> None:
    seed_database(session)
    assets, total = list_assets(session)
    assert total == 4
    assert [asset.name for asset in assets] == ["AP-LOBBY-01", "FW-EDGE-01", "SRV-NAS-01", "SW-CORE-01"]


def test_list_assets_filters(session: Session) -> None:
    seed_database(session)
    degraded, total = list_assets(session, status=AssetStatus.degraded)
    assert total == 1
    assert degraded[0].id == SW

    servers, total = list_assets(session, asset_type=AssetType.server)
    assert total == 1
    assert servers[0].id == SRV

    found, total = list_assets(session, query="core")
    assert total == 1
    assert found[0].name == "SW-CORE-01"


def test_list_assets_paginates(session: Session) -> None:
    seed_database(session)
    first, total = list_assets(session, limit=2, offset=0)
    second, _ = list_assets(session, limit=2, offset=2)
    assert total == 4
    assert [asset.name for asset in first] == ["AP-LOBBY-01", "FW-EDGE-01"]
    assert [asset.name for asset in second] == ["SRV-NAS-01", "SW-CORE-01"]
    assert {asset.id for asset in first}.isdisjoint({asset.id for asset in second})


def test_get_asset_loads_detail_and_handles_missing(session: Session) -> None:
    seed_database(session)
    asset = get_asset(session, FW)
    assert asset is not None
    assert len(asset.interfaces) == 2
    assert len(asset.services) == 2
    assert get_asset(session, "00000000-0000-4000-8000-000000000000") is None


def test_latest_metrics_returns_last_sample_per_metric(session: Session) -> None:
    seed_database(session)
    captured_at, latest = latest_by_metric(session, FW)
    assert captured_at is not None
    assert set(latest) == {
        MetricName.cpu,
        MetricName.memory,
        MetricName.uptime,
        MetricName.latency,
        MetricName.packet_loss,
    }
    assert latest[MetricName.cpu].value == 23.5
    assert latest[MetricName.latency].value == 13.1


def test_latest_metrics_is_empty_without_samples(session: Session) -> None:
    seed_database(session)
    captured_at, latest = latest_by_metric(session, SRV)
    assert captured_at is None
    assert latest == {}


def test_series_is_ordered_and_limited_to_newest(session: Session) -> None:
    seed_database(session)
    samples = list_series(
        session,
        FW,
        MetricName.latency,
        date_from=datetime(2026, 12, 7, 11, 58),
        date_to=datetime(2026, 12, 7, 12, 0),
    )
    assert [sample.value for sample in samples] == [11.8, 12.4, 13.1]

    limited = list_series(session, FW, MetricName.latency, limit=2)
    assert [sample.value for sample in limited] == [12.4, 13.1]


def test_incidents_are_prioritized_and_filterable(session: Session) -> None:
    seed_database(session)
    incidents, total = list_incidents(session)
    assert total == 3
    assert [incident.asset_id for incident in incidents] == [AP, SW, FW]

    acknowledged, total = list_incidents(session, status=IncidentStatus.acknowledged)
    assert total == 1
    assert acknowledged[0].asset_id == SW

    critical, total = list_incidents(session, severity=IncidentSeverity.critical)
    assert total == 1
    assert critical[0].asset_id == AP


def test_get_incident_returns_sorted_events(session: Session) -> None:
    seed_database(session)
    incidents, _ = list_incidents(session)
    incident = get_incident(session, incidents[0].id)
    assert incident is not None
    assert len(incident.events) == 1
    assert incident.events[0].type.value == "opened"

    acknowledged, _ = list_incidents(session, status=IncidentStatus.acknowledged)
    incident = get_incident(session, acknowledged[0].id)
    assert incident is not None
    assert [event.type.value for event in incident.events] == ["opened", "acknowledged"]


def test_audit_events_are_filtered_and_ordered(session: Session) -> None:
    seed_database(session)
    events, total = list_audit_events(session)
    assert total == 0
    assert events == []

    actor = "88888888-8888-4888-8888-888888888881"
    session.add(
        AuditEvent(
            actor_id=actor,
            action=AuditAction.read,
            resource_type="asset",
            resource_id=FW,
            result=AuditResult.success,
            trace_id="trace-teste",
            created_at=datetime(2026, 12, 7, 12, 0),
        )
    )
    session.commit()

    events, total = list_audit_events(session, actor_id=actor, action=AuditAction.read)
    assert total == 1
    assert events[0].resource_id == FW
    assert events[0].trace_id == "trace-teste"
