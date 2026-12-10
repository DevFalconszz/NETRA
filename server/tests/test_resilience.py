"""Falhas sintéticas controladas; sem rede ou equipamento real."""

import threading

import pytest
from fastapi.testclient import TestClient

from app.adapters.contracts import AdapterTimeout, AdapterUnavailable
from app.adapters.mock import MockAdapter
from app.adapters.runner import AdapterRunner
from app.main import app


def test_readiness_recovers_after_database_connection_failure(migrated_engine, monkeypatch):
    client = TestClient(app)
    original = migrated_engine.connect

    def fail_connection():
        raise RuntimeError("segredo-interno-sintetico")

    monkeypatch.setattr(migrated_engine, "connect", fail_connection)
    failed = client.get("/api/v1/health/ready")
    assert failed.status_code == 503
    assert failed.json()["checks"] == {"database": "error", "migrations": "pending"}
    assert "segredo-interno-sintetico" not in failed.text
    assert client.get("/api/v1/health").status_code == 200
    monkeypatch.setattr(migrated_engine, "connect", original)
    assert client.get("/api/v1/health/ready").status_code == 200


def test_exhausted_retries_do_not_break_subsequent_read(monkeypatch):
    adapter = MockAdapter()
    attempts = []

    def unavailable(*, timeout_seconds):
        attempts.append(timeout_seconds)
        raise AdapterUnavailable()

    original = adapter.list_assets
    monkeypatch.setattr(adapter, "list_assets", unavailable)
    runner = AdapterRunner(adapter, max_attempts=3, backoff_seconds=0)
    try:
        with pytest.raises(AdapterUnavailable):
            runner.run("list_assets", timeout_seconds=1)
        assert len(attempts) == 3
        monkeypatch.setattr(adapter, "list_assets", original)
        assert len(runner.run("list_assets", timeout_seconds=1)) == 4
    finally:
        runner.close()


def test_source_recovers_only_after_timed_out_call_finishes(monkeypatch):
    adapter = MockAdapter()
    entered, release = threading.Event(), threading.Event()
    original = adapter.list_assets

    def blocked(*, timeout_seconds):
        entered.set()
        release.wait(5)
        return []

    monkeypatch.setattr(adapter, "list_assets", blocked)
    runner = AdapterRunner(adapter)
    try:
        with pytest.raises(AdapterTimeout):
            runner.run("list_assets", timeout_seconds=0.02)
        assert entered.is_set() and runner.busy
        with pytest.raises(AdapterUnavailable):
            runner.run("list_assets", timeout_seconds=1)
        release.set()
        # A aquisição sincroniza com o callback que libera a chamada anterior.
        assert runner._lock.acquire(timeout=2)
        runner._lock.release()
        monkeypatch.setattr(adapter, "list_assets", original)
        assert len(runner.run("list_assets", timeout_seconds=1)) == 4
    finally:
        release.set()
        runner.close()
