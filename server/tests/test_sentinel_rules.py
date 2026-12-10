from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from app.adapters.contracts import MetricSample
from app.models import IncidentSeverity, MetricName
from app.sentinel.rules import RULES, RuleState, Transition, evaluate

ASSET = UUID("11111111-1111-4111-8111-111111111111")
BASE = datetime(2026, 12, 7, tzinfo=timezone.utc)


def make_sample(metric, value, step):
    from app.core.metric_definitions import METRIC_UNITS

    return MetricSample(id=uuid4(), asset_id=ASSET, metric=metric, unit=METRIC_UNITS[metric],
                        value=value, captured_at=BASE + timedelta(minutes=step))


@pytest.mark.parametrize("metric,severity", [
    (MetricName.cpu, IncidentSeverity.high), (MetricName.memory, IncidentSeverity.medium),
    (MetricName.latency, IncidentSeverity.high), (MetricName.packet_loss, IncidentSeverity.critical),
])
def test_three_cycles_open_and_recover_with_hysteresis(metric, severity):
    rule = RULES[metric]
    assert rule.severity == severity
    state = RuleState(ASSET, metric)
    for step in range(3):
        state, event = evaluate(state, make_sample(metric, rule.open_at, step))
        assert event == (Transition.opened if step == 2 else None)
    assert state.active
    state, event = evaluate(state, make_sample(metric, rule.recover_below, 3))
    assert state.active and event is None
    for step in range(4, 7):
        state, event = evaluate(state, make_sample(metric, rule.recover_below - 0.1, step))
        assert event == (Transition.resolved if step == 6 else None)
    assert not state.active


def test_missing_and_normal_values_reset_counts_without_inventing_zero():
    state = RuleState(ASSET, MetricName.cpu)
    state, _ = evaluate(state, make_sample(MetricName.cpu, 95, 0))
    state, _ = evaluate(state, None)
    assert not state.active and state.consecutive == 0
    state, _ = evaluate(state, make_sample(MetricName.cpu, 95, 1))
    state, _ = evaluate(state, make_sample(MetricName.cpu, 89, 2))
    assert state.consecutive == 0
    for i in range(3, 6):
        state, event = evaluate(state, make_sample(MetricName.cpu, 95, i))
    assert event == Transition.opened
    state, event = evaluate(state, None)
    assert state.active and event is None


def test_duplicate_out_of_order_wrong_asset_and_invalid_rejected():
    original = make_sample(MetricName.cpu, 95, 1)
    state, _ = evaluate(RuleState(ASSET, MetricName.cpu), original)
    for item in (original, make_sample(MetricName.cpu, 95, 0),
                 original.model_copy(update={"asset_id": uuid4(), "captured_at": BASE + timedelta(days=2)})):
        with pytest.raises(ValueError):
            evaluate(state, item)
    with pytest.raises(ValidationError):
        evaluate(state, original.model_copy(update={"value": 101}))
    with pytest.raises(ValueError):
        evaluate(RuleState(ASSET, MetricName.uptime), None)


@pytest.mark.parametrize("kwargs", [
    {"active": 1}, {"consecutive": True}, {"consecutive": -1}, {"consecutive": 3},
    {"last_captured_at": datetime(2026, 1, 1)},
])
def test_reject_invalid_state(kwargs):
    with pytest.raises(ValueError):
        RuleState(ASSET, MetricName.cpu, **kwargs)
