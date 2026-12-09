import shutil
import socket
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID

import pytest

from app.adapters.contracts import AdapterDataError, AdapterHealth, ReadOnlyAdapter
from app.adapters.mock import FIXTURES, MockAdapter

FW = UUID("11111111-1111-4111-8111-111111111111")
UNKNOWN = UUID("11111111-1111-4111-8111-111111111114")
START = datetime(2026, 12, 7, 11, 58, tzinfo=timezone.utc)
END = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)


def test_snapshot_complete_deterministic_and_offline(monkeypatch):
    def reject_network(*args, **kwargs):
        raise AssertionError("Rede não é permitida no mock")
    monkeypatch.setattr(socket, "socket", reject_network)
    adapter = MockAdapter()
    assert isinstance(adapter, ReadOnlyAdapter)
    assert adapter.health(timeout_seconds=1) == AdapterHealth.ok
    assert adapter.capabilities(timeout_seconds=1).model_dump() == {"assets": True, "metrics": True, "incidents": True}
    assets = adapter.list_assets(timeout_seconds=1)
    assert len(assets) == 4
    assert {item.status.value for item in assets} == {"healthy", "degraded", "down", "unknown"}
    assert all(item.source.value == "mock" for item in assets)
    assert len(adapter.get_asset(FW, timeout_seconds=1).interfaces) == 2
    assert len(adapter.get_asset(FW, timeout_seconds=1).services) == 2
    assert adapter.get_asset(UUID(int=0), timeout_seconds=1) is None
    assert len(adapter.list_incidents(timeout_seconds=1)) == 3
    assert assets == MockAdapter().list_assets(timeout_seconds=1)
    assets.clear()
    assert len(adapter.list_assets(timeout_seconds=1)) == 4


def test_metrics_window_inclusive_and_missing_is_empty():
    adapter = MockAdapter()
    metrics = adapter.read_metrics(FW, START, END, timeout_seconds=1)
    assert metrics == sorted(metrics, key=lambda item: (item.captured_at, str(item.id)))
    assert metrics[0].captured_at == START
    assert metrics[-1].captured_at == END
    assert adapter.read_metrics(UNKNOWN, START, END, timeout_seconds=1) == []
    assert adapter.read_metrics(UUID(int=0), START, END, timeout_seconds=1) == []
    assert adapter.read_metrics(FW, END, END, timeout_seconds=1)


@pytest.mark.parametrize("start,end", [
    (END, START), (START.replace(tzinfo=None), END),
    (START.astimezone(timezone(timedelta(hours=1))), END),
])
def test_reject_invalid_window(start, end):
    with pytest.raises(ValueError):
        MockAdapter().read_metrics(FW, start, end, timeout_seconds=1)


@pytest.mark.parametrize("timeout", [0, -1, float("nan"), float("inf"), True])
def test_reject_invalid_timeout(timeout):
    adapter = MockAdapter()
    for call in (
        lambda: adapter.health(timeout_seconds=timeout),
        lambda: adapter.capabilities(timeout_seconds=timeout),
        lambda: adapter.list_assets(timeout_seconds=timeout),
        lambda: adapter.get_asset(FW, timeout_seconds=timeout),
        lambda: adapter.read_metrics(FW, START, END, timeout_seconds=timeout),
        lambda: adapter.list_incidents(timeout_seconds=timeout),
    ):
        with pytest.raises(ValueError):
            call()


def test_bad_or_missing_fixtures_return_safe_error(tmp_path: Path):
    with pytest.raises(AdapterDataError) as error:
        MockAdapter(tmp_path)
    assert str(tmp_path) not in str(error.value)
    shutil.copytree(FIXTURES, tmp_path / "fixtures")
    (tmp_path / "fixtures" / "assets.json").write_text('{"invalid":', encoding="utf-8")
    with pytest.raises(AdapterDataError) as error:
        MockAdapter(tmp_path / "fixtures")
    assert "invalid" not in str(error.value)
