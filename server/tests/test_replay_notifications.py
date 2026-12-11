from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest

from app.models import IncidentSeverity, MetricName
from app.sentinel.replay import ReplayEvent
from app.sentinel.replay_notifications import simulate_notifications
from app.sentinel.rules import Transition

BASE = datetime(2026, 12, 7, tzinfo=timezone.utc)
FIRST = UUID("11111111-1111-4111-8111-111111111111")
SECOND = UUID("22222222-2222-4222-8222-222222222222")


def event(asset, metric, transition, minute):
    return ReplayEvent(asset, metric, BASE + timedelta(minutes=minute), transition, IncidentSeverity.high)


def test_deduplicates_per_asset_and_metric_and_reopens():
    events = (
        event(FIRST, MetricName.cpu, Transition.opened, 0),
        event(FIRST, MetricName.cpu, Transition.opened, 1),
        event(SECOND, MetricName.cpu, Transition.opened, 2),
        event(FIRST, MetricName.memory, Transition.opened, 3),
        event(FIRST, MetricName.cpu, Transition.resolved, 4),
        event(FIRST, MetricName.cpu, Transition.opened, 5),
    )
    decisions = simulate_notifications(events)
    assert [decision.would_notify for decision in decisions] == [True, False, True, True, False, True]
    assert tuple(decision.event for decision in decisions) == events
    assert simulate_notifications(events) == decisions


def test_rejects_unordered_or_naive_events():
    first = event(FIRST, MetricName.cpu, Transition.opened, 1)
    earlier = event(FIRST, MetricName.cpu, Transition.resolved, 0)
    with pytest.raises(ValueError, match="ordem"):
        simulate_notifications((first, earlier))
    naive = ReplayEvent(FIRST, MetricName.cpu, datetime(2026, 12, 7), Transition.opened, IncidentSeverity.high)
    with pytest.raises(ValueError, match="fuso"):
        simulate_notifications((naive,))


def test_empty_input_produces_no_decisions():
    assert simulate_notifications(()) == ()
