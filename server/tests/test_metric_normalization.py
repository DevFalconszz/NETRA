from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.adapters.contracts import AdapterDataError, MetricSample
from app.adapters.mock import MockAdapter
from app.adapters.runner import AdapterRunner
from app.core.metric_definitions import METRIC_UNITS
from app.models import MetricName

ASSET = UUID("11111111-1111-4111-8111-111111111111")
SAMPLE = UUID("55555555-5555-4555-8555-555555555555")


def sample(**changes):
    data = {"id": SAMPLE, "asset_id": ASSET, "metric": "cpu", "unit": "percent", "value": 0,
            "captured_at": "2026-12-07T10:00:00-02:00"}
    data.update(changes)
    return MetricSample.model_validate(data)


@pytest.mark.parametrize("metric", list(MetricName))
def test_all_canonical_names_and_units(metric):
    unit = METRIC_UNITS[metric]
    result = sample(metric=metric.value, unit=unit.value, value=0)
    assert result.metric == metric and result.unit == unit
    assert result.captured_at == datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
    assert result.captured_at.utcoffset() == timedelta(0)


@pytest.mark.parametrize("metric", ["cpu", "memory", "packet_loss"])
def test_percent_boundaries(metric):
    assert sample(metric=metric, value=100).value == 100
    with pytest.raises(ValidationError):
        sample(metric=metric, value=100.001)


@pytest.mark.parametrize("changes", [
    {"metric": "cpu", "unit": "seconds"},
    {"metric": "uptime", "unit": "percent"},
    {"metric": "latency", "unit": "seconds"},
    {"metric": "métrica-desconhecida"},
    {"value": -0.01}, {"value": float("nan")}, {"value": float("inf")},
    {"value": True}, {"value": "12"}, {"value": None},
    {"captured_at": "2026-12-07T10:00:00"},
])
def test_invalid_samples_are_rejected(changes):
    with pytest.raises(ValidationError):
        sample(**changes)


@pytest.mark.parametrize("metric,unit", [("uptime", "seconds"), ("latency", "milliseconds")])
def test_nonnegative_unbounded_metrics(metric, unit):
    assert sample(metric=metric, unit=unit, value=123456).value == 123456
    with pytest.raises(ValidationError):
        sample(metric=metric, unit=unit, value=-1)


def test_runner_revalidates_copied_invalid_sample(monkeypatch):
    adapter = MockAdapter()
    invalid = sample().model_copy(update={"value": 101})
    monkeypatch.setattr(adapter, "read_metrics", lambda *args, **kwargs: [invalid])
    runner = AdapterRunner(adapter)
    try:
        with pytest.raises(AdapterDataError):
            runner.run("read_metrics", ASSET, datetime.now(timezone.utc), datetime.now(timezone.utc), timeout_seconds=1)
    finally:
        runner.close()
