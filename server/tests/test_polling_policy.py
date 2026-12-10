"""Política de coleta sintética, sem scheduler ou acesso externo."""

import math
from dataclasses import FrozenInstanceError

import pytest

from app.sentinel.polling import PollingPolicy


def test_defaults_jitter_backoff_and_recovery():
    policy = PollingPolicy()
    assert policy.timeout_seconds == 10
    assert policy.next_delay_seconds(consecutive_failures=0, jitter_sample=0.5) == 60
    assert policy.next_delay_seconds(consecutive_failures=0, jitter_sample=0) == 54
    assert policy.next_delay_seconds(consecutive_failures=0, jitter_sample=1) == pytest.approx(66)
    assert [policy.next_delay_seconds(consecutive_failures=n, jitter_sample=0.5) for n in (1, 2, 3, 4)] == [60, 120, 240, 300]
    assert policy.next_delay_seconds(consecutive_failures=10**100, jitter_sample=0.5) == 300
    assert policy.next_delay_seconds(consecutive_failures=0, jitter_sample=0.5) == 60


def test_clamps_jitter_at_minimum_and_maximum():
    assert PollingPolicy(interval_seconds=15).next_delay_seconds(consecutive_failures=0, jitter_sample=0) == 15
    assert PollingPolicy(interval_seconds=300).next_delay_seconds(consecutive_failures=0, jitter_sample=1) == 300
    assert PollingPolicy(interval_seconds=300).next_delay_seconds(consecutive_failures=2, jitter_sample=0) == 270


@pytest.mark.parametrize("value", [True, None, "60", -1, 0, 14.99, 300.01, math.nan, math.inf, 10**1000])
def test_rejects_invalid_interval(value):
    with pytest.raises(ValueError):
        PollingPolicy(interval_seconds=value)


@pytest.mark.parametrize("value", [True, None, "10", -1, 0, 0.0001, 61, math.nan, math.inf, 10**1000])
def test_rejects_invalid_timeout(value):
    with pytest.raises(ValueError):
        PollingPolicy(timeout_seconds=value)


@pytest.mark.parametrize("value", [True, None, "1", -1, 1.5])
def test_rejects_invalid_failure_count(value):
    with pytest.raises(ValueError):
        PollingPolicy().next_delay_seconds(consecutive_failures=value, jitter_sample=0.5)


@pytest.mark.parametrize("value", [True, None, "0.5", -0.01, 1.01, math.nan, math.inf, 10**1000])
def test_rejects_invalid_jitter(value):
    with pytest.raises(ValueError):
        PollingPolicy().next_delay_seconds(consecutive_failures=0, jitter_sample=value)


def test_policy_is_immutable_and_accepts_boundaries():
    policy = PollingPolicy(interval_seconds=15, timeout_seconds=15)
    with pytest.raises(FrozenInstanceError):
        policy.interval_seconds = 30
    assert PollingPolicy(interval_seconds=300, timeout_seconds=0.001).timeout_seconds == 0.001
