"""Importação local explícita do inventário sintético do adaptador mock.

Não conecta fontes reais, não remove dados e não substitui o seed completo.
"""

from datetime import datetime, timezone

from sqlalchemy import func, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.adapters.mock import MockAdapter
from app.adapters.runner import AdapterRunner
from app.core.config import get_settings
from app.db import engine
from app.models import Asset, Incident, Interface, MetricSample, Service, Site

_SITE_ID = "22222222-2222-4222-8222-222222222222"


def import_mock_inventory(database: Engine, adapter: MockAdapter) -> int:
    """Insere snapshot em inventário vazio numa transação SQLite exclusiva.

    Apenas o adaptador mock local é aceito, sem gerenciamento de usuários,
    auditoria ou sessões. A escrita é serializada com BEGIN IMMEDIATE.
    """
    if type(adapter) is not MockAdapter:
        raise ValueError("Apenas o adaptador sintético local é permitido.")
    if database.dialect.name != "sqlite":
        raise ValueError("Importação sintética disponível apenas para SQLite.")
    runner = AdapterRunner(adapter)
    try:
        assets = runner.run("list_assets", timeout_seconds=1)
    finally:
        runner.close()
    if not assets or any(str(item.site_id) != _SITE_ID or item.source.value != "mock" for item in assets):
        raise ValueError("Snapshot sintético inválido.")
    with Session(database) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        for model in (Site, Asset, Interface, Service, MetricSample, Incident):
            if db.scalar(select(func.count()).select_from(model)):
                raise ValueError("Importação recusada: o inventário contém dados.")
        site = Site(id=_SITE_ID, name="Site Sintético · Matriz", description="Inventário fictício para testes locais.",
                    created_at=datetime(2026, 12, 1, 9, tzinfo=timezone.utc))
        db.add(site)
        for item in assets:
            asset = Asset(id=str(item.id), site=site, name=item.name, type=item.type, status=item.status,
                          source=item.source, vendor=item.vendor, model=item.model, last_seen_at=item.last_seen_at,
                          created_at=item.created_at, updated_at=item.updated_at)
            asset.interfaces = [Interface(id=str(port.id), name=port.name, mac=port.mac,
                                          ip_address=port.ip_address, prefix=port.prefix,
                                          vlan_id=port.vlan_id, status=port.status) for port in item.interfaces]
            asset.services = [Service(id=str(service.id), name=service.name, protocol=service.protocol,
                                      port=service.port, state=service.state) for service in item.services]
            db.add(asset)
        db.commit()
    return len(assets)


def main() -> None:
    if get_settings().env != "development":
        raise SystemExit("Importação mock permitida somente em ambiente development.")
    count = import_mock_inventory(engine, MockAdapter())
    print(f"Inventário sintético carregado: {count} ativos.")


if __name__ == "__main__":
    main()
