import os

import pytest

from app.integrations import cli
from app.integrations.errors import BadResponse, CredentialRejected, IdentityChanged, NotSupported, Unreachable
from app.integrations.http import ReadOnlyClient, normalize_pin, parse_base, probe_fingerprint
from app.integrations.pfsense import PfSenseAdapter, gateway_status, number, uptime_seconds
from app.integrations.service import IntegrationService
from app.integrations.unifi import UnifiAdapter, device_state
from app.integrations.vault import KEY_FILE, CredentialVault, Entry, VaultError
from tests.fake_equipment import KEY, FakeEquipment, pfsense_routes, unifi_routes


# ---------- cofre ----------
def test_vault_roundtrip_is_encrypted_and_private(tmp_path):
    vault = CredentialVault(tmp_path / "v")
    vault.put("unifi", Entry("unifi", "https://192.0.2.1", "AA", KEY, {"site": "default"}))
    raw = (tmp_path / "v" / "vault.enc").read_bytes()
    assert KEY.encode() not in raw and b"192.0.2.1" not in raw
    entry = vault.get("unifi")
    assert entry.secret == KEY and entry.options == {"site": "default"} and KEY not in repr(entry)
    assert vault.names() == ["unifi"] and vault.get("pfsense") is None
    assert oct((tmp_path / "v").stat().st_mode & 0o777) == "0o700"
    assert oct((tmp_path / "v" / KEY_FILE).stat().st_mode & 0o777) == "0o600"
    assert vault.delete("unifi") and not vault.delete("unifi")


def test_vault_detects_tampering_missing_key_and_loose_permissions(tmp_path):
    vault = CredentialVault(tmp_path / "v")
    vault.put("unifi", Entry("unifi", "https://192.0.2.1", None, KEY))
    data = tmp_path / "v" / "vault.enc"
    original = data.read_bytes()
    data.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
    with pytest.raises(VaultError):
        vault.get("unifi")
    data.write_bytes(original)
    os.chmod(tmp_path / "v" / KEY_FILE, 0o644)
    with pytest.raises(VaultError, match="chmod 600"):
        vault.get("unifi")
    os.chmod(tmp_path / "v" / KEY_FILE, 0o600)
    (tmp_path / "v" / KEY_FILE).unlink()
    with pytest.raises(VaultError, match="ausente"):  # nunca regenera a chave sobre dados existentes
        vault.put("pfsense", Entry("pfsense", "https://192.0.2.2", None, KEY))


def test_vault_rejects_bad_input_and_shared_directory(tmp_path):
    vault = CredentialVault(tmp_path / "v")
    for bad in (Entry("x", "https://a", None, KEY), Entry("unifi", "https://a", None, ""), Entry("unifi", "https://a", None, "a\nb")):
        with pytest.raises(VaultError):
            vault.put("unifi", bad)
    with pytest.raises(VaultError):
        vault.put("Nome Inválido", Entry("unifi", "https://a", None, KEY))
    shared = tmp_path / "shared"
    shared.mkdir(mode=0o755)
    shared.chmod(0o755)
    with pytest.raises(VaultError, match="privado"):
        CredentialVault(shared).put("unifi", Entry("unifi", "https://a", None, KEY))


# ---------- cliente somente leitura ----------
def client(equipment, pin="auto", header="X-API-KEY", key=KEY):
    return ReadOnlyClient(equipment.url, header=(header, key), pin=equipment.fingerprint if pin == "auto" else pin, timeout=3)


def test_client_has_only_get_and_validates_inputs(tmp_path):
    assert not any(hasattr(ReadOnlyClient, name) for name in ("post", "put", "delete", "patch", "request"))
    for url in ("http://x", "https://u:p@x", "https://x?q=1", "https://x#f", "ftp://x"):
        with pytest.raises(ValueError):
            parse_base(url)
    with FakeEquipment(tmp_path, unifi_routes()) as equipment:
        c = client(equipment)
        for path in ("relativo", "/../etc", "/a b", "http://evil/x", "/x\r\nHost: y"):
            with pytest.raises(ValueError):
                c.get_json(path)
    with pytest.raises(ValueError):
        ReadOnlyClient("https://x", header=("X-API-KEY", "a\r\nb"), pin=None)


def test_pinned_identity_is_checked_before_the_key_is_sent(tmp_path):
    with FakeEquipment(tmp_path, unifi_routes()) as equipment:
        assert probe_fingerprint(equipment.url, 3) == equipment.fingerprint
        wrong = ":".join(["00"] * 32)
        with pytest.raises(IdentityChanged):
            client(equipment, pin=wrong).get_json("/proxy/network/integration/v1/info")
        assert equipment.requests == [] and equipment.unauthenticated == 0   # nenhum pedido (nem a chave) chegou
        assert client(equipment).get_json("/proxy/network/integration/v1/info") == {"applicationVersion": "10.1.78"}
        assert equipment.requests == [("GET", "/proxy/network/integration/v1/info")]


def test_unpinned_self_signed_certificate_is_refused(tmp_path):
    with FakeEquipment(tmp_path, unifi_routes()) as equipment:
        with pytest.raises(Unreachable, match="não é confiável"):
            client(equipment, pin=None).get_json("/proxy/network/integration/v1/info")
        assert equipment.requests == []


def test_error_mapping_never_leaks_secret_or_url(tmp_path):
    with FakeEquipment(tmp_path, unifi_routes()) as equipment:
        with pytest.raises(CredentialRejected) as rejected:
            client(equipment, key="OUTRA-CHAVE-ERRADA").get_json("/proxy/network/integration/v1/info")
        with pytest.raises(NotSupported) as missing:
            client(equipment).get_json("/inexistente")
        for error in (rejected.value, missing.value):
            assert "OUTRA-CHAVE" not in str(error) and equipment.url not in str(error) and KEY not in str(error)
    dead = ReadOnlyClient("https://127.0.0.1:9", header=("X-API-KEY", KEY), pin=None, timeout=1)
    with pytest.raises(Unreachable):
        dead.get_json("/x")


def test_oversized_and_non_json_responses_are_rejected(tmp_path, monkeypatch):
    import app.integrations.http as http

    with FakeEquipment(tmp_path, {"/grande": lambda q: {"x": "a" * 5000}}) as equipment:
        monkeypatch.setattr(http, "MAX_BYTES", 1000)
        with pytest.raises(BadResponse, match="grande"):
            client(equipment).get_json("/grande")


def test_normalize_pin():
    assert normalize_pin("ab" * 32) == ":".join(["AB"] * 32)
    with pytest.raises(ValueError):
        normalize_pin("123")


# ---------- UniFi ----------
@pytest.mark.parametrize("base", ["/proxy/network/integration", "/integration"])
def test_unifi_detects_base_path_and_summarizes(tmp_path, base):
    with FakeEquipment(tmp_path, unifi_routes(base)) as equipment:
        adapter = UnifiAdapter(client(equipment))
        assert adapter.detect() == "10.1.78" and adapter.base == base
        overview = adapter.overview()
        assert overview["site"]["name"] == "Default" and overview["devices_total"] == 2
        sw, ap = overview["devices"]
        assert sw["state"] == "online" and sw["cpu_percent"] == 12.5 and sw["firmware_updatable"] is True and sw["uptime_seconds"] == 86400
        assert ap["state"] == "offline" and ap["cpu_percent"] is None   # sem estatística: "sem informação", não zero
        assert overview["clients"] == {"total": 3, "wired": 1, "wireless": 1, "other": 1}
        assert "macAddress" not in str(overview) and "00:11:22" not in str(overview)


def test_unifi_clients_omit_mac_and_resolve_uplink(tmp_path):
    with FakeEquipment(tmp_path, unifi_routes()) as equipment:
        adapter = UnifiAdapter(client(equipment))
        adapter.detect()
        rows = adapter.clients()
        assert [r["type"] for r in rows] == ["wireless", "wired", "other"]
        assert rows[0]["uplink"] == "AP-SALA-EXEMPLO" and rows[2]["name"] == "Sem nome"
        assert "AA:BB" not in str(rows)


def test_unifi_pagination_follows_total(tmp_path):
    with FakeEquipment(tmp_path, unifi_routes(page_size=1)) as equipment:
        adapter = UnifiAdapter(client(equipment))
        adapter.detect()
        assert adapter.overview()["devices_total"] == 2
        assert adapter.overview()["clients"]["total"] == 3


def test_unifi_unsupported_when_no_known_base(tmp_path):
    with FakeEquipment(tmp_path, {}) as equipment:
        with pytest.raises(NotSupported):
            UnifiAdapter(client(equipment)).detect()


def test_unifi_unknown_states_are_not_online():
    assert device_state("ONLINE") == "online" and device_state("UPDATING") == "other"
    assert device_state(None) == "unknown" and device_state(5) == "unknown"


# ---------- pfSense ----------
def test_pfsense_overview_parses_tolerantly(tmp_path):
    with FakeEquipment(tmp_path, pfsense_routes(), header="X-API-Key") as equipment:
        adapter = PfSenseAdapter(client(equipment, header="X-API-Key"))
        assert adapter.detect() == "2.9.2"
        overview = adapter.overview()
        wan, wan2 = overview["gateways"]
        assert (wan["status"], wan["latency_ms"], wan["loss_percent"]) == ("online", 16.2, 0.0)
        assert (wan2["status"], wan2["latency_ms"], wan2["loss_percent"]) == ("down", None, 100.0)
        system = overview["system"]
        assert system["cpu_percent"] == 7 and system["load_average"] == 0.31 and system["uptime_seconds"] == 93784
        assert [i["status"] for i in overview["interfaces"]] == ["up", "down"] and overview["interfaces"][0]["errors"] == 3
        assert overview["interfaces"][1]["errors"] is None
        assert [(s["name"], s["running"]) for s in overview["services"]] == [("dhcpd", True), ("unbound", False)]


def test_pfsense_rejects_unexpected_shapes(tmp_path):
    routes = {"/api/v2/status/gateways": lambda q: {"code": 200, "data": {"nao": "lista"}},
              "/api/v2/status/system": lambda q: {"code": 500, "data": {}}, "/api/v2/system/version": lambda q: ["x"]}
    with FakeEquipment(tmp_path, routes, header="X-API-Key") as equipment:
        adapter = PfSenseAdapter(client(equipment, header="X-API-Key"))
        for call in (adapter.gateways, adapter.system, adapter.detect):
            with pytest.raises(BadResponse):
                call()


def test_number_and_uptime_helpers():
    assert number("16.2ms") == 16.2 and number("~") is None and number(True) is None and number(None) is None
    assert uptime_seconds("2 Days 00 Hours") == 172800 and uptime_seconds(60) == 60 and uptime_seconds(None) is None
    assert gateway_status("none") == "online" and gateway_status("highdelay") == "degraded" and gateway_status("x") == "unknown"


# ---------- serviço ----------
def make_service(tmp_path, unifi=None, pfsense=None, ttl=20.0, clock=None):
    vault = CredentialVault(tmp_path / "vault")
    if unifi:
        vault.put("unifi", Entry("unifi", unifi.url, unifi.fingerprint, KEY))
    if pfsense:
        vault.put("pfsense", Entry("pfsense", pfsense.url, pfsense.fingerprint, KEY))
    kwargs = {"clock": clock} if clock else {}
    return IntegrationService(vault, timeout=3, cache_seconds=ttl, **kwargs)


def test_service_states_isolation_and_link(tmp_path):
    with FakeEquipment(tmp_path / "u", unifi_routes()) as unifi:
        service = make_service(tmp_path, unifi=unifi)   # pfSense não configurado
        states = {s["name"]: s["state"] for s in service.states()}
        assert states == {"unifi": "connected", "pfsense": "not_configured"}
        assert service.link() == {"state": "not_configured", "overall": "unknown", "gateways": [], "retrieved_at": service.link()["retrieved_at"]}
        assert service.clients()["state"] == "connected" and len(service.clients()["data"]) == 3


def test_service_link_overall_reflects_worst_gateway(tmp_path):
    with FakeEquipment(tmp_path / "p", pfsense_routes(), header="X-API-Key") as pfsense:
        link = make_service(tmp_path, pfsense=pfsense).link()
        assert link["state"] == "connected" and link["overall"] == "down"
        assert {g["name"] for g in link["gateways"]} == {"WAN_EXEMPLO", "WAN2_EXEMPLO"}


def test_service_caches_and_negative_caches(tmp_path):
    now = [0.0]
    with FakeEquipment(tmp_path / "u", unifi_routes()) as unifi:
        service = make_service(tmp_path, unifi=unifi, ttl=20, clock=lambda: now[0])
        service.overview("unifi")
        first = len(unifi.requests)
        service.overview("unifi")
        assert len(unifi.requests) == first            # cache positivo
        now[0] = 21
        service.overview("unifi")
        assert len(unifi.requests) > first             # expirou
        # credencial recusada: uma única tentativa por 60 s (não martela nem bloqueia a conta)
        vault = CredentialVault(tmp_path / "vault")
        vault.put("unifi", Entry("unifi", unifi.url, unifi.fingerprint, "CHAVE-REVOGADA"))
        now[0] = 100
        assert service.overview("unifi")["state"] == "credential_rejected"
        calls = unifi.unauthenticated
        now[0] = 130
        assert service.overview("unifi")["state"] == "credential_rejected" and unifi.unauthenticated == calls
        now[0] = 200
        service.overview("unifi")
        assert unifi.unauthenticated > calls


def test_service_maps_identity_change_unreachable_and_vault_error(tmp_path):
    with FakeEquipment(tmp_path / "u", unifi_routes()) as unifi:
        vault = CredentialVault(tmp_path / "vault")
        vault.put("unifi", Entry("unifi", unifi.url, ":".join(["11"] * 32), KEY))
        vault.put("pfsense", Entry("pfsense", "https://127.0.0.1:9", None, KEY))
        service = IntegrationService(vault, timeout=1, cache_seconds=0)
        assert service.overview("unifi")["state"] == "identity_changed" and unifi.requests == []
        assert service.overview("pfsense")["state"] == "unreachable"
        (tmp_path / "vault" / "vault.enc").write_bytes(b"lixo")
        assert make_service(tmp_path).overview("unifi")["state"] == "vault_error"
    with pytest.raises(KeyError):
        service.overview("outro")


# ---------- CLI ----------
def run_cli(monkeypatch, tmp_path, *args, env=None):
    monkeypatch.setenv("NETRA_INTEGRATIONS_DIR", str(tmp_path / "vault"))
    from app.core.config import get_settings

    get_settings.cache_clear()
    for key, value in (env or {}).items():
        monkeypatch.setenv(key, value)
    try:
        return cli.main(list(args))
    finally:
        get_settings.cache_clear()


def test_cli_add_requires_matching_pin_then_stores_encrypted(tmp_path, monkeypatch, capsys):
    with FakeEquipment(tmp_path / "u", unifi_routes()) as unifi:
        env = {"NETRA_TEST_KEY": KEY}
        bad = run_cli(monkeypatch, tmp_path, "add", "unifi", "--url", unifi.url, "--pin", ":".join(["22"] * 32), "--secret-env", "NETRA_TEST_KEY", env=env)
        assert bad == 1 and unifi.requests == []        # impressão digital divergente: a chave nem é enviada
        assert run_cli(monkeypatch, tmp_path, "add", "unifi", "--url", unifi.url, "--pin", unifi.fingerprint, "--secret-env", "NETRA_TEST_KEY", env=env) == 0
        out = capsys.readouterr().out
        assert "Conectado" in out and KEY not in out
        assert run_cli(monkeypatch, tmp_path, "test", "unifi") == 0
        assert run_cli(monkeypatch, tmp_path, "list") == 0 and KEY not in capsys.readouterr().out
        assert run_cli(monkeypatch, tmp_path, "remove", "unifi") == 0
        assert CredentialVault(tmp_path / "vault").names() == []


def test_cli_add_with_wrong_key_saves_nothing(tmp_path, monkeypatch, capsys):
    with FakeEquipment(tmp_path / "u", unifi_routes()) as unifi:
        code = run_cli(monkeypatch, tmp_path, "add", "unifi", "--url", unifi.url, "--pin", unifi.fingerprint,
                       "--secret-env", "NETRA_TEST_KEY", env={"NETRA_TEST_KEY": "ERRADA"})
        assert code == 1 and "recusada" in capsys.readouterr().err
        assert CredentialVault(tmp_path / "vault").names() == []


def test_cli_interactive_confirmation_can_cancel(tmp_path, monkeypatch, capsys):
    with FakeEquipment(tmp_path / "u", unifi_routes()) as unifi:
        monkeypatch.setattr("builtins.input", lambda prompt="": "nao")
        assert run_cli(monkeypatch, tmp_path, "add", "unifi", "--url", unifi.url) == 1
        assert unifi.requests == [] and "Cancelado" in capsys.readouterr().out
