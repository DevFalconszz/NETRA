from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest

from app.adapters.contracts import MetricSample
from app.adapters.mock import MockAdapter
from app.models import IncidentSeverity, MetricName
from app.sentinel.replay import replay_mock
from app.sentinel.replay_notifications import simulate_notifications
from app.sentinel.rules import Transition

BASE = datetime(2026, 12, 7, tzinfo=timezone.utc)
ASSET = UUID("11111111-1111-4111-8111-111111111111")


def sample(value, minute):
    return MetricSample(id=uuid4(), asset_id=ASSET, metric=MetricName.cpu, unit="percent",
                        value=value, captured_at=BASE + timedelta(minutes=minute))


def test_replays_fixture_through_mock_and_evaluator_without_effects():
    adapter = MockAdapter()
    before = adapter.list_incidents(timeout_seconds=1)
    first = replay_mock(adapter, BASE, BASE + timedelta(days=2))
    assert first == replay_mock(adapter, BASE, BASE + timedelta(days=2))
    assert adapter.list_incidents(timeout_seconds=1) == before


def test_synthetic_transitions_are_ordered_and_isolated(monkeypatch):
    adapter = MockAdapter()
    rows = [sample(value, i) for i, value in enumerate([95, 95, 95, 70, 70, 70])]
    monkeypatch.setattr(adapter, "read_metrics", lambda asset_id, *args, **kwargs:
                        list(reversed(rows)) if asset_id == ASSET else [])
    events = replay_mock(adapter, BASE, BASE + timedelta(days=1))
    assert [event.transition for event in events] == [Transition.opened, Transition.resolved]
    assert all(event.asset_id == ASSET and event.severity == IncidentSeverity.high for event in events)
    assert replay_mock(adapter, BASE, BASE + timedelta(days=1)) == events
    assert [decision.would_notify for decision in simulate_notifications(events)] == [True, False]


def test_duplicate_sample_is_rejected_and_non_mock_is_denied(monkeypatch):
    adapter = MockAdapter()
    row = sample(95, 0)
    monkeypatch.setattr(adapter, "read_metrics", lambda asset_id, *args, **kwargs:
                        [row, row] if asset_id == ASSET else [])
    with pytest.raises(ValueError, match="repetida"):
        replay_mock(adapter, BASE, BASE + timedelta(days=1))
    with pytest.raises(ValueError, match="mock"):
        replay_mock(object(), BASE, BASE + timedelta(days=1))


def test_invalid_window_is_rejected():
    with pytest.raises(ValueError):
        replay_mock(MockAdapter(), BASE + timedelta(days=1), BASE)
