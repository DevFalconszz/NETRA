"""Adaptador determinístico com fixtures locais; nunca acessa rede."""

import json
import math
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID

from pydantic import ValidationError

from app.adapters.contracts import (
    AdapterCapabilities,
    AdapterDataError,
    AdapterHealth,
    Asset,
    Incident,
    Interface,
    MetricSample,
    ReadOnlyAdapter,
    Service,
)

FIXTURES = Path(__file__).resolve().parents[3] / "contracts" / "fixtures" / "mvp"


def _timeout(value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError("timeout_seconds deve ser um número positivo e finito.")


class MockAdapter(ReadOnlyAdapter):
    """Snapshot em memória, carregado uma vez na construção.

    O carregamento de arquivos ocorre na construção e não possui deadline; as
    chamadas seguintes operam apenas em memória. O AdapterRunner limita a
    espera das chamadas, mas não controla a leitura de arquivos na construção.
    """

    def __init__(self, fixture_dir: Path = FIXTURES) -> None:
        def load(name: str):
            return json.loads((fixture_dir / name).read_text(encoding="utf-8"))

        try:
            manifest = load("manifest.json")
            if manifest.get("synthetic") is not True or manifest.get("fixture_version") != "1.0.0":
                raise ValueError("Manifesto inválido")
            assets = [Asset.model_validate(row) for row in load("assets.json")]
            interfaces = [Interface.model_validate(row) for row in load("interfaces.json")]
            services = [Service.model_validate(row) for row in load("services.json")]
            metrics = [MetricSample.model_validate(row) for row in load("metric-samples.json")]
            incidents = [Incident.model_validate({k: v for k, v in row.items() if k != "events"})
                         for row in load("incidents.json")]
            ids = {asset.id for asset in assets}
            if len(ids) != len(assets) or any(asset.source.value != "mock" for asset in assets):
                raise ValueError("Ativos inválidos")
            if any(item.asset_id not in ids for item in [*interfaces, *services, *metrics]):
                raise ValueError("Referência inválida")
            if any(item.asset_id is not None and item.asset_id not in ids for item in incidents):
                raise ValueError("Referência inválida")
            self._assets = tuple(sorted((asset.model_copy(update={
                "interfaces": tuple(sorted((item for item in interfaces if item.asset_id == asset.id), key=lambda item: str(item.id))),
                "services": tuple(sorted((item for item in services if item.asset_id == asset.id), key=lambda item: str(item.id))),
            }) for asset in assets), key=lambda item: (item.name, str(item.id))))
            self._metrics = tuple(sorted(metrics, key=lambda item: (item.captured_at, str(item.id))))
            self._incidents = tuple(sorted(incidents, key=lambda item: (item.opened_at, str(item.id))))
        except (OSError, ValueError, TypeError, KeyError, AttributeError, ValidationError):
            # Não transmitir caminho nem dados brutos dos arquivos.
            raise AdapterDataError() from None

    def health(self, *, timeout_seconds: float) -> AdapterHealth:
        _timeout(timeout_seconds)
        return AdapterHealth.ok  # Saúde do snapshot, não dos ativos.

    def capabilities(self, *, timeout_seconds: float) -> AdapterCapabilities:
        _timeout(timeout_seconds)
        return AdapterCapabilities(assets=True, metrics=True, incidents=True)

    def list_assets(self, *, timeout_seconds: float) -> list[Asset]:
        _timeout(timeout_seconds)
        return list(self._assets)

    def get_asset(self, asset_id: UUID, *, timeout_seconds: float) -> Asset | None:
        _timeout(timeout_seconds)
        return next((asset for asset in self._assets if asset.id == asset_id), None)

    def read_metrics(self, asset_id: UUID, since: datetime, until: datetime, *, timeout_seconds: float) -> list[MetricSample]:
        _timeout(timeout_seconds)
        if (not isinstance(since, datetime) or not isinstance(until, datetime)
                or since.utcoffset() != timedelta(0) or until.utcoffset() != timedelta(0) or since > until):
            raise ValueError("A janela deve usar datas UTC e início não posterior ao fim.")
        return [item for item in self._metrics if item.asset_id == asset_id and since <= item.captured_at <= until]

    def list_incidents(self, *, timeout_seconds: float) -> list[Incident]:
        _timeout(timeout_seconds)
        return list(self._incidents)
