import logging
import threading

import pytest

from app.adapters.contracts import (
    AdapterAuthError,
    AdapterDataError,
    AdapterTimeout,
    AdapterUnavailable,
)
from app.adapters.mock import MockAdapter
from app.adapters.runner import AdapterRunner


def test_mock_read_and_operation_allowlist():
    runner = AdapterRunner(MockAdapter())
    try:
        assert len(runner.run("list_assets", timeout_seconds=1)) == 4
        with pytest.raises(ValueError):
            runner.run("__dict__", timeout_seconds=1)
        with pytest.raises(ValueError):
            runner.run("health", timeout_seconds=0)
    finally:
        runner.close()


def test_transient_failure_retries_but_auth_does_not(monkeypatch):
    adapter = MockAdapter()
    calls = []
    original = adapter.list_assets
    def transient(*, timeout_seconds):
        calls.append(timeout_seconds)
        if len(calls) < 3:
            raise AdapterUnavailable()
        return original(timeout_seconds=timeout_seconds)
    monkeypatch.setattr(adapter, "list_assets", transient)
    runner = AdapterRunner(adapter, max_attempts=3, backoff_seconds=0)
    try:
        assert len(runner.run("list_assets", timeout_seconds=1)) == 4
        assert len(calls) == 3
        calls.clear()
        def auth_failure(*, timeout_seconds):
            calls.append(timeout_seconds)
            raise AdapterAuthError()
        monkeypatch.setattr(adapter, "list_assets", auth_failure)
        with pytest.raises(AdapterAuthError):
            runner.run("list_assets", timeout_seconds=1)
        assert len(calls) == 1
    finally:
        runner.close()


def test_timeout_keeps_source_busy_but_other_source_works(monkeypatch):
    adapter = MockAdapter()
    release = threading.Event()
    entered = threading.Event()
    def blocked(*, timeout_seconds):
        entered.set()
        release.wait(timeout=5)
        return []
    monkeypatch.setattr(adapter, "list_assets", blocked)
    runner = AdapterRunner(adapter)
    other = AdapterRunner(MockAdapter())
    try:
        with pytest.raises(AdapterTimeout):
            runner.run("list_assets", timeout_seconds=0.05)
        assert entered.is_set()
        with pytest.raises(AdapterUnavailable):
            runner.run("list_assets", timeout_seconds=1)
        assert len(other.run("list_assets", timeout_seconds=1)) == 4
    finally:
        release.set()
        runner.close()
        other.close()


def test_unexpected_exception_is_sanitized(monkeypatch, caplog):
    adapter = MockAdapter()
    def fail(*, timeout_seconds):
        raise RuntimeError("segredo-sintetico")
    monkeypatch.setattr(adapter, "list_assets", fail)
    # O Alembic (fileConfig, via migrated_engine em outros testes) desativa loggers já existentes: reativa os do NETRA.
    for name, existing in list(logging.root.manager.loggerDict.items()):
        if name.startswith("netra") and isinstance(existing, logging.Logger):
            monkeypatch.setattr(existing, "disabled", False)
    runner = AdapterRunner(adapter)
    try:
        with caplog.at_level(logging.INFO, logger="netra.adapters"):
            with pytest.raises(AdapterDataError) as error:
                runner.run("list_assets", timeout_seconds=1)
        assert "segredo-sintetico" not in str(error.value)
        assert "segredo-sintetico" not in caplog.text
        assert "adapter_data_error" in caplog.text
    finally:
        runner.close()


def test_rejects_raw_vendor_response(monkeypatch):
    adapter = MockAdapter()
    monkeypatch.setattr(adapter, "list_assets", lambda **kwargs: [{"raw": "segredo"}])
    runner = AdapterRunner(adapter)
    try:
        with pytest.raises(AdapterDataError) as error:
            runner.run("list_assets", timeout_seconds=1)
        assert "segredo" not in str(error.value)
    finally:
        runner.close()


@pytest.mark.parametrize("attempts,backoff", [(0, 0), (4, 0), (True, 0), (1, -1), (1, float("nan"))])
def test_reject_invalid_policy(attempts, backoff):
    with pytest.raises(ValueError):
        AdapterRunner(MockAdapter(), max_attempts=attempts, backoff_seconds=backoff)
