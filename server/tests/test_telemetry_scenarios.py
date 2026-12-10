"""Os cenários são dados estáticos, não resultados de coleta real."""

from datetime import datetime, timezone

from app.adapters.mock import MockAdapter
from app.models import AssetStatus, MetricName
from app.sentinel.rules import RULES, RuleState, evaluate


def test_fixture_scenarios_have_synthetic_normal_degraded_down_and_missing_data():
    mock = MockAdapter()
    assets = {asset.name: asset for asset in mock.list_assets(timeout_seconds=1)}
    expected = {"FW-EDGE-01": AssetStatus.healthy, "SW-CORE-01": AssetStatus.degraded,
                "AP-LOBBY-01": AssetStatus.down, "SRV-NAS-01": AssetStatus.unknown}
    assert {name: assets[name].status for name in expected} == expected
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    end = datetime(2027, 1, 1, tzinfo=timezone.utc)
    by_asset = {name: mock.read_metrics(assets[name].id, start, end, timeout_seconds=1) for name in expected}
    assert by_asset["FW-EDGE-01"] and by_asset["SW-CORE-01"] and by_asset["AP-LOBBY-01"]
    assert not by_asset["SRV-NAS-01"]
    assert all(m.value < RULES[m.metric].open_at for m in by_asset["FW-EDGE-01"] if m.metric in RULES)
    assert any(m.metric == MetricName.latency and m.value >= 100 for m in by_asset["SW-CORE-01"])
    assert any(m.metric == MetricName.packet_loss and m.value >= 5 for m in by_asset["AP-LOBBY-01"])
    # Valores de fixture não simulam três ciclos consecutivos ruins: o estado
    # declarado no inventário não prova que uma regra abriu um incidente.
    state = RuleState(assets["SW-CORE-01"].id, MetricName.latency)
    for metric in [m for m in by_asset["SW-CORE-01"] if m.metric == MetricName.latency]:
        state, transition = evaluate(state, metric)
        assert transition is None
    assert not state.active
