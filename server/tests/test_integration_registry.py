"""Registro de integrações: regras de cadastro, carregamento isolado de contribuições e contrato do exemplo."""

import importlib.util
import logging
import sys
import textwrap
from pathlib import Path

import pytest
from fastapi.testclient import TestClient  # noqa: F401  (usado pela fixture reutilizada)

from app.integrations import registry
from app.integrations.registry import IntegrationSpec
from tests.adapter_contract import check_integration_contract
from tests.fake_equipment import FakeEquipment
from tests.test_console import console  # noqa: F401  (fixture reutilizada)

EXAMPLE = Path(__file__).resolve().parents[2] / "docs" / "development" / "examples" / "demo_adapter.py"
TOKEN = "TOKEN-SINTETICO-DEMO"


def noop(*args, **kwargs):
    return None


def spec(kind="teste_x", **over):
    base = dict(kind=kind, label="Teste", make_client=noop, make_adapter=noop, summarize=noop, report=noop)
    base.update(over)
    return IntegrationSpec(**base)


def load_example():
    module_spec = importlib.util.spec_from_file_location("demo_adapter_exemplo", EXAMPLE)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module


@pytest.fixture()
def demo():
    registry.unregister("demo")
    load_example()
    yield registry.require("demo")
    registry.unregister("demo")


def test_builtin_integrations_are_registered_with_their_capabilities():
    assert registry.kinds() == ("unifi", "pfsense") and registry.kinds(core_api_only=True) == ("unifi", "pfsense")
    unifi, pf = registry.require("unifi"), registry.require("pfsense")
    assert unifi.clients and unifi.local_account and unifi.actions and not pf.clients and not pf.local_account and pf.actions
    assert registry.get("naoexiste") is None
    with pytest.raises(KeyError):
        registry.require("naoexiste")


@pytest.mark.parametrize("kind", ["", "Maiusculas", "1comeca_com_numero", "com-hifen", "tem espaco", "a" * 31, "x-actions", "../etc"])
def test_register_rejects_invalid_kinds(kind):
    with pytest.raises(ValueError):
        registry.register(spec(kind))
    assert registry.get(kind) is None


def test_register_validates_callables_duplicates_and_allows_idempotent_reregistration():
    with pytest.raises(ValueError, match="make_client"):
        registry.register(spec("teste_y", make_client="não é função"))
    with pytest.raises(ValueError, match="label"):
        registry.register(spec("teste_y", label=""))
    ok = registry.register(spec("teste_z"))
    try:
        assert registry.register(ok) is ok and "teste_z" in registry.kinds() and "teste_z" not in registry.kinds(core_api_only=True)
        with pytest.raises(ValueError, match="Já existe"):
            registry.register(spec("teste_z"))
        with pytest.raises(ValueError, match="Já existe"):
            registry.register(spec("unifi"))                                    # contribuidor não sobrescreve um sistema existente
    finally:
        registry.unregister("teste_z")


def test_contrib_loader_isolates_a_broken_module(tmp_path, monkeypatch, caplog):
    package = tmp_path / "pacote_contrib_teste"
    package.mkdir()
    (package / "__init__.py").write_text("")
    (package / "bom.py").write_text(textwrap.dedent("""
        from app.integrations.registry import IntegrationSpec, register
        n = lambda *a, **k: None
        register(IntegrationSpec("contrib_ok", "Contrib OK", n, n, n, n))
    """))
    (package / "quebrado.py").write_text("raise RuntimeError('módulo com defeito')\n")
    (package / "_privado.py").write_text("raise RuntimeError('não deve ser importado')\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    logging.getLogger("netra.integrations").disabled = False      # o Alembic (fileConfig) desativa loggers existentes em outros testes
    try:
        with caplog.at_level("ERROR", logger="netra.integrations"):
            loaded = registry.load_contrib("pacote_contrib_teste")
        assert loaded == ["bom"] and registry.get("contrib_ok") is not None            # o defeituoso não derruba o Core nem os demais
        assert "quebrado" in caplog.text and "_privado" not in caplog.text
        assert registry.load_contrib("pacote_que_nao_existe") == []
    finally:
        registry.unregister("contrib_ok")
        sys.modules.pop("pacote_contrib_teste.bom", None)


def test_example_adapter_passes_the_full_integration_contract(demo, tmp_path):
    routes = {
        "/v1/status": lambda q: {"version": "1.2.3", "uptime": 7200},
        "/v1/ports": lambda q: {"ports": [{"name": "p1", "link": "up", "mac": "AA:BB:CC:DD:EE:01"}, {"name": "p2", "link": "down", "mac": "AA:BB:CC:DD:EE:02"}]},
    }
    fake = FakeEquipment(tmp_path / "fake", routes, header="Authorization", key=f"Bearer {TOKEN}")
    with fake:
        check_integration_contract("demo", fake, TOKEN, tmp_path)


def test_example_adapter_maps_data_without_inventing_or_leaking(demo, tmp_path):
    routes = {"/v1/status": lambda q: {"version": "9"}, "/v1/ports": lambda q: {"ports": [{"name": "p1", "link": "up", "mac": "AA:BB:CC:DD:EE:01"}, "lixo"]}}
    with FakeEquipment(tmp_path / "f", routes, header="Authorization", key=f"Bearer {TOKEN}") as fake:
        from app.integrations.vault import Entry
        entry = Entry("demo", fake.url, fake.fingerprint, TOKEN, {})
        client = demo.make_client(entry, 3.0)
        adapter = demo.make_adapter(client, entry)
        assert adapter.detect() == "9"
        view = adapter.overview()
        assert view["uptime_seconds"] is None and view["ports_total"] == 1 and view["ports"] == [{"name": "p1", "state": "up"}]
        assert "AA:BB" not in str(view)


def test_console_rejects_unknown_kinds_and_actions_for_integrations_without_a_catalog(console, demo):  # noqa: F811
    client, _, _ = console
    assert client.post("/api/integrations/naoexiste/test").status_code == 404
    assert client.delete("/api/integrations/naoexiste").status_code == 404
    assert client.post("/api/integrations/naoexiste/report").status_code == 404
    assert client.post("/api/integrations/demo/test").status_code == 404                 # registrada, mas sem credencial guardada
    refused = client.post("/api/integrations/demo/action-key", json={"secret": "x"})
    assert refused.status_code == 409 and "ações" in refused.json()["error"]            # ações exigem entrada no catálogo do motor
    listing = client.get("/api/integrations").json()["data"]
    assert {r["name"] for r in listing} == {"unifi", "pfsense", "demo"}                  # a Central lista todos os sistemas registrados


def test_core_api_exposes_only_contract_integrations(demo):
    from app.integrations.service import IntegrationService
    from app.integrations.vault import CredentialVault

    service = IntegrationService(CredentialVault(Path("/nonexistent-vault-dir")))
    assert [r["name"] for r in service.states(core_api_only=True)] == ["unifi", "pfsense"]
