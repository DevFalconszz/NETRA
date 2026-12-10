import logging
import threading
from uuid import uuid4

import pytest

from app.adapters.contracts import AdapterAuthError, AdapterUnavailable
from app.adapters.mock import MockAdapter
from app.sentinel.polling import PollingPolicy
from app.sentinel.scheduler import SyntheticScheduler


@pytest.fixture
def sentinel_capture(caplog, monkeypatch):
    logger = logging.getLogger("netra.sentinel")
    # Alembic usa fileConfig e pode desativar loggers importados anteriormente.
    monkeypatch.setattr(logger, "disabled", False)
    logger.addHandler(caplog.handler)
    try:
        yield caplog
    finally:
        logger.removeHandler(caplog.handler)


def test_periodic_reads_apply_policy_and_stop(monkeypatch):
    adapter = MockAdapter()
    cycles = []
    completed = threading.Event()
    delays = []

    def read(*, timeout_seconds):
        cycles.append(timeout_seconds)
        if len(cycles) <= 2:
            raise AdapterUnavailable()
        if len(cycles) >= 4:
            completed.set()
        return []

    def delay(self, *, consecutive_failures, jitter_sample):
        delays.append(consecutive_failures)
        return 0.001

    monkeypatch.setattr(adapter, "list_assets", read)
    monkeypatch.setattr(PollingPolicy, "next_delay_seconds", delay)
    scheduler = SyntheticScheduler(uuid4(), adapter, PollingPolicy(timeout_seconds=2))
    try:
        scheduler.start()
        assert completed.wait(3)
    finally:
        assert scheduler.stop(timeout_seconds=3)
    assert delays[:2] == [1, 0]
    assert all(0 < timeout <= 2 for timeout in cycles)
    health = scheduler.health_snapshot()
    assert health.completed >= 3 and health.failed == 1 and health.succeeded >= 2
    assert health.consecutive_failures == 0 and health.last_error is None
    assert health.last_completed_at.utcoffset().total_seconds() == 0
    with pytest.raises(RuntimeError):
        scheduler.start()


def test_source_reservation_survives_timeout_and_stop(monkeypatch):
    source = uuid4()
    adapter = MockAdapter()
    entered, release, exited = threading.Event(), threading.Event(), threading.Event()

    def blocked(*, timeout_seconds):
        entered.set()
        release.wait(5)
        exited.set()
        return []

    monkeypatch.setattr(adapter, "list_assets", blocked)
    first = SyntheticScheduler(source, adapter, PollingPolicy(timeout_seconds=0.02))
    second = SyntheticScheduler(source, MockAdapter())
    try:
        first.start()
        assert entered.wait(2)
        assert first.stop(timeout_seconds=2)
        with pytest.raises(RuntimeError, match="reservada"):
            second.start()
    finally:
        release.set()
        assert exited.wait(2)
        first.stop(timeout_seconds=2)
    # A callback que libera o runner pode terminar depois do adaptador sinalizar.
    with first._runner._lock:
        pass
    try:
        second.start()
    finally:
        assert second.stop(timeout_seconds=2)


def test_other_source_runs_and_auth_failure_pauses_without_leaking(monkeypatch, sentinel_capture):
    caplog = sentinel_capture
    entered = threading.Event()
    adapter = MockAdapter()

    def auth(*, timeout_seconds):
        entered.set()
        raise AdapterAuthError()

    monkeypatch.setattr(adapter, "list_assets", auth)
    first = SyntheticScheduler(uuid4(), adapter)
    second_adapter = MockAdapter()
    second_entered = threading.Event()
    monkeypatch.setattr(second_adapter, "list_assets", lambda **kwargs: (second_entered.set() or []))
    second = SyntheticScheduler(uuid4(), second_adapter)
    try:
        with caplog.at_level(logging.INFO, logger="netra.sentinel"):
            first.start()
            second.start()
            assert entered.wait(2) and second_entered.wait(2)
            assert first.stop(timeout_seconds=2)
            assert second.stop(timeout_seconds=2)
        assert "synthetic_cycle_auth_paused" in caplog.text
        health = first.health_snapshot()
        assert health.completed == health.failed == 1
        assert health.auth_paused and health.last_error == "auth"
    finally:
        first.stop(timeout_seconds=2)
        second.stop(timeout_seconds=2)


def test_stop_before_start_and_validation():
    scheduler = SyntheticScheduler(uuid4(), MockAdapter())
    assert scheduler.stop()
    with pytest.raises(RuntimeError):
        scheduler.start()
    with pytest.raises(ValueError):
        scheduler.stop(timeout_seconds=float("nan"))
    with pytest.raises(ValueError):
        SyntheticScheduler("not-a-uuid", MockAdapter())


def test_unexpected_adapter_error_does_not_leak(monkeypatch, sentinel_capture):
    caplog = sentinel_capture
    adapter = MockAdapter()
    called = threading.Event()

    def fail(*, timeout_seconds):
        called.set()
        raise RuntimeError("segredo-sintetico")

    monkeypatch.setattr(adapter, "list_assets", fail)
    scheduler = SyntheticScheduler(uuid4(), adapter)
    try:
        with caplog.at_level(logging.INFO):
            scheduler.start()
            assert called.wait(2)
            assert scheduler.stop(timeout_seconds=2)
        assert "segredo-sintetico" not in caplog.text
        assert "synthetic_cycle_failed" in caplog.text
    finally:
        scheduler.stop(timeout_seconds=2)
