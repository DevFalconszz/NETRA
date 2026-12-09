import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.adapters.contracts import (
    AdapterAuthError,
    AdapterCapabilities,
    AdapterDataError,
    AdapterHealth,
    AdapterTimeout,
    AdapterUnavailable,
    AdapterUnsupported,
    Asset,
    Incident,
    Interface,
    MetricSample,
    ReadOnlyAdapter,
    Service,
)

ASSET_ID = UUID("11111111-1111-4111-8111-111111111111")
SITE_ID = UUID("22222222-2222-4222-8222-222222222222")
NOW = datetime(2026, 12, 7, tzinfo=timezone.utc)


class TestAdapter(ReadOnlyAdapter):
    __test__ = False

    def health(self, *, timeout_seconds):
        return AdapterHealth.ok

    def capabilities(self, *, timeout_seconds):
        return AdapterCapabilities(assets=True)

    def list_assets(self, *, timeout_seconds):
        return [Asset(id=ASSET_ID, site_id=SITE_ID, name="mock", type="firewall", status="unknown",
                      source="mock", created_at=NOW, updated_at=NOW)]

    def get_asset(self, asset_id, *, timeout_seconds):
        return next((asset for asset in self.list_assets(timeout_seconds=timeout_seconds) if asset.id == asset_id), None)

    def read_metrics(self, asset_id, since, until, *, timeout_seconds):
        raise AdapterUnsupported()

    def list_incidents(self, *, timeout_seconds):
        raise AdapterUnsupported()


def test_interface_requires_all_methods_and_no_write_operations():
    with pytest.raises(TypeError):
        ReadOnlyAdapter()
    adapter = TestAdapter()
    assert adapter.capabilities(timeout_seconds=1).assets
    assert not adapter.capabilities(timeout_seconds=1).metrics
    assert adapter.health(timeout_seconds=1) == AdapterHealth.ok
    assert adapter.get_asset(ASSET_ID, timeout_seconds=1).status.value == "unknown"
    assert adapter.get_asset(UUID(int=0), timeout_seconds=1) is None
    assert not any(name.startswith(("set_", "delete_", "write_")) for name in vars(ReadOnlyAdapter))
    with pytest.raises(AdapterUnsupported):
        adapter.read_metrics(ASSET_ID, NOW, NOW, timeout_seconds=1)


@pytest.mark.parametrize("exception,code", [
    (AdapterUnavailable, "unavailable"), (AdapterAuthError, "auth"),
    (AdapterTimeout, "timeout"), (AdapterDataError, "data"), (AdapterUnsupported, "unsupported"),
])
def test_error_taxonomy_has_safe_fixed_messages(exception, code):
    error = exception()
    assert error.code == code
    assert str(error)
    with pytest.raises(TypeError):
        exception("segredo")


def test_canonical_models_reject_raw_fields_naive_times_and_nonfinite_values():
    asset = TestAdapter().list_assets(timeout_seconds=1)[0]
    with pytest.raises(ValidationError):
        Asset(**{**asset.model_dump(), "vendor_payload": "segredo"})
    with pytest.raises(ValidationError):
        Asset(**{**asset.model_dump(), "created_at": datetime(2026, 1, 1)})
    with pytest.raises(ValidationError):
        MetricSample(id=ASSET_ID, asset_id=ASSET_ID, metric="cpu", value=float("nan"),
                     unit="percent", captured_at=NOW)


def test_existing_synthetic_contract_fixtures_parse():
    fixtures = Path(__file__).resolve().parents[2] / "contracts" / "fixtures" / "mvp"
    for filename, model in (("assets.json", Asset), ("interfaces.json", Interface),
                            ("services.json", Service), ("metric-samples.json", MetricSample)):
        for item in json.loads((fixtures / filename).read_text(encoding="utf-8")):
            model.model_validate(item)
    for item in json.loads((fixtures / "incidents.json").read_text(encoding="utf-8")):
        Incident.model_validate({key: value for key, value in item.items() if key != "events"})
