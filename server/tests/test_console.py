import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app import tls_setup
from app.console.server import create_console_app
from app.integrations.connect import compatibility_report
from app.integrations.vault import CredentialVault, Entry
from app.main import app as core_app
from app.paths import Layout
from tests.fake_equipment import KEY, FakeEquipment, pfsense_routes, unifi_routes

TOKEN = "token-de-teste-do-console"
PORT = 5555


class FakeSupervisor:
    port = 8443
    running = False
    pid = None

    def __init__(self):
        self.started = 0

    def healthy(self, timeout=1.5):
        return self.running

    def start(self):
        self.running = True
        self.started += 1

    def stop(self, timeout=6.0):
        self.running = False

    def wait_healthy(self, seconds=20.0):
        return self.running

    def tail(self, lines=200):
        return ["linha 1", "linha 2"]


@pytest.fixture()
def console(tmp_path):
    layout = Layout(tmp_path / "home")
    layout.ensure()
    supervisor = FakeSupervisor()
    app = create_console_app(layout, TOKEN, supervisor, create_engine(layout.database_url))
    app.state.port = PORT
    client = TestClient(app, base_url=f"http://127.0.0.1:{PORT}")
    client.cookies.set("netra_console", TOKEN)
    client.headers.update({"X-Netra-Console": "1"})
    return client, layout, supervisor


# ---------- proteções ----------
def test_rejects_foreign_host_missing_cookie_and_forged_writes(console):
    client, _, _ = console
    assert client.get("/api/state", headers={"host": "evil.example:5555"}).status_code == 421
    assert client.get("/api/state", headers={"host": "127.0.0.1:9999"}).status_code == 421   # porta errada
    anonymous = TestClient(client.app, base_url=f"http://127.0.0.1:{PORT}")
    assert anonymous.get("/api/state").status_code == 401
    assert anonymous.get("/").status_code == 401
    assert anonymous.get("/api/ping").json()["app"] == "netra-central"           # sem dados
    no_header = TestClient(client.app, base_url=f"http://127.0.0.1:{PORT}")
    no_header.cookies.set("netra_console", TOKEN)
    assert no_header.post("/api/core/stop").status_code == 403                    # sem cabeçalho customizado
    assert client.post("/api/core/stop", headers={"origin": "http://evil.example"}).status_code == 403
    assert client.post("/api/core/stop", headers={"origin": f"http://127.0.0.1:{PORT}"}).status_code == 200


def test_token_exchange_sets_strict_httponly_cookie(console):
    client, _, _ = console
    fresh = TestClient(client.app, base_url=f"http://127.0.0.1:{PORT}", follow_redirects=False)
    assert fresh.get("/?t=errado").status_code == 401
    redirect = fresh.get(f"/?t={TOKEN}")
    assert redirect.status_code == 303
    cookie = redirect.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    page = client.get("/")
    assert page.status_code == 200 and "Central de Comando" in page.text


def test_security_headers_and_static_allowlist(console):
    client, _, _ = console
    response = client.get("/")
    assert "default-src 'none'" in response.headers["content-security-policy"] and response.headers["cache-control"] == "no-store"
    assert "script-src 'self'" in response.headers["content-security-policy"] and "unsafe-inline" not in response.headers["content-security-policy"]
    assert client.get("/static/app.js").status_code == 200 and client.get("/static/app.css").status_code == 200
    assert client.get("/static/..%2Fserver.py").status_code in (404, 422) and client.get("/static/outro.txt").status_code == 404
    page = client.get("/").text
    assert "http://" not in page.replace("http://127.0.0.1", "") and "https://" not in page and "<script>" not in page   # sem inline/externos


def test_no_provisioning_route_exists_on_the_core_api():
    paths = " ".join(getattr(r, "path", "") for r in core_app.routes).lower()
    assert "console" not in paths and "setup" not in paths and "backup" not in paths


# ---------- configuração inicial ----------
def test_setup_flow_creates_admin_and_certificate_once(console):
    client, layout, supervisor = console
    state = client.get("/api/state").json()
    assert state["setup"] == {"initialized": False, "database_ready": False, "tls_ready": False}
    assert client.post("/api/core/start").status_code == 409                       # não inicia sem configurar
    assert client.post("/api/setup", json={"username": "ab", "password": "curta"}).status_code == 422
    done = client.post("/api/setup", json={"username": "admin.teste", "password": "senha-sintetica-123"})
    assert done.status_code == 200 and len(done.json()["fingerprint"]) == 95
    assert (layout.tls / tls_setup.KEY_NAME).exists() and oct(layout.database.stat().st_mode & 0o777) == "0o600"
    after = client.get("/api/state").json()
    assert after["setup"]["initialized"] and after["phone"]["fingerprint"] == done.json()["fingerprint"]
    assert client.post("/api/setup", json={"username": "outro", "password": "senha-sintetica-123"}).status_code == 409
    assert "senha-sintetica" not in json.dumps(after)
    assert client.post("/api/core/start").json()["running"] is True and supervisor.started == 1
    assert client.post("/api/core/restart").json()["running"] is True
    assert client.get("/api/logs").json()["lines"] == ["linha 1", "linha 2"]


def test_backup_requires_strong_passphrase_and_lists_files(console):
    client, layout, _ = console
    client.post("/api/setup", json={"username": "admin.teste", "password": "senha-sintetica-123"})
    assert client.post("/api/backup", json={"passphrase": "curta"}).status_code == 422
    made = client.post("/api/backup", json={"passphrase": "senha-de-backup-forte"})
    assert made.status_code == 200 and made.json()["file"].endswith(".nbk")
    from app import backup

    assert backup.verify(next(layout.backups.glob("*.nbk")), passphrase="senha-de-backup-forte")["schema_revision"]
    assert len(client.get("/api/backups").json()["data"]) == 1


# ---------- integrações ----------
def test_connect_integration_requires_matching_fingerprint_and_hides_secret(console, tmp_path):
    client, layout, _ = console
    with FakeEquipment(tmp_path / "u", unifi_routes()) as unifi:
        probe = client.post("/api/integrations/probe", json={"url": unifi.url})
        assert probe.json()["fingerprint"] == unifi.fingerprint
        wrong = client.post("/api/integrations/unifi/connect", json={"url": unifi.url, "fingerprint": ":".join(["00"] * 32), "secret": KEY})
        assert wrong.status_code == 400 and unifi.requests == [] and CredentialVault(layout.integrations).names() == []
        bad_key = client.post("/api/integrations/unifi/connect", json={"url": unifi.url, "fingerprint": unifi.fingerprint, "secret": "ERRADA"})
        assert bad_key.status_code == 400 and "Nada foi salvo" in bad_key.json()["error"] and CredentialVault(layout.integrations).names() == []
        ok = client.post("/api/integrations/unifi/connect", json={"url": unifi.url, "fingerprint": unifi.fingerprint, "secret": KEY, "site": "default"})
        assert ok.status_code == 200 and ok.json()["version"] == "10.1.78"
        listing = client.get("/api/integrations").json()["data"]
        assert {i["name"]: i["state"] for i in listing} == {"unifi": "connected", "pfsense": "not_configured"}
        net = client.get("/api/network").json()
        assert net["unifi"]["data"]["clients"]["total"] == 3 and net["link"]["overall"] == "unknown"
        assert client.post("/api/integrations/unifi/test").json()["version"] == "10.1.78"
        for response in (probe, wrong, bad_key, ok, client.get("/api/integrations"), client.get("/api/network")):
            assert KEY not in response.text and "AA:BB:CC" not in response.text
        assert client.delete("/api/integrations/unifi").json() == {"removed": True}
        assert client.get("/api/integrations").json()["data"][0]["state"] in ("not_configured",)


def test_compatibility_report_has_only_field_names_and_states(console, tmp_path):
    client, layout, _ = console
    with FakeEquipment(tmp_path / "u", unifi_routes()) as unifi, FakeEquipment(tmp_path / "p", pfsense_routes(), header="X-API-Key") as pf:
        vault = CredentialVault(layout.integrations)
        vault.put("unifi", Entry("unifi", unifi.url, unifi.fingerprint, KEY))
        vault.put("pfsense", Entry("pfsense", pf.url, pf.fingerprint, KEY))
        reports = {k: client.post(f"/api/integrations/{k}/report").json() for k in ("unifi", "pfsense")}
        text = json.dumps(reports)
        for secret in (KEY, "SW-CORE-EXEMPLO", "192.0.2.", "AA:BB:CC", "16.2ms", "2.9.2", "00:11:22", unifi.url, pf.url):
            assert secret not in text, secret
        unifi_rows = {r["path"].rsplit("/", 1)[-1]: r for r in reports["unifi"]["endpoints"]}
        assert unifi_rows["info"]["result"] == "ok" and "applicationVersion" in unifi_rows["info"]["shape"]["keys"]
        devices = next(r for r in reports["unifi"]["endpoints"] if r["path"].endswith("/devices"))
        assert "firmwareVersion" in devices["shape"]["item_keys"] and devices["shape"]["count"] == 2
        gateways = next(r for r in reports["pfsense"]["endpoints"] if r["path"].endswith("/gateways"))
        assert gateways["result"] == "ok" and "delay" in gateways["shape"]["item_keys"] and "code" in gateways["envelope_keys"]
    direct = compatibility_report(Entry("pfsense", "https://127.0.0.1:9", None, KEY), "pfsense", timeout=1)
    assert {r["result"] for r in direct["endpoints"]} == {"unreachable"}


# ---------- modo de interação ----------
def test_mode_defaults_read_only_requires_acknowledgement_and_panic_works(console):
    client, layout, _ = console
    state = client.get("/api/mode").json()
    assert state["mode"] == "read_only" and state["enabled"] == [] and all(not a["enabled"] for a in state["actions"])
    assert client.post("/api/mode", json={"mode": "interactive", "enabled": ["pfsense.wol.send"]}).status_code == 400      # sem confirmação
    assert client.post("/api/mode", json={"mode": "interactive", "enabled": ["formatar.tudo"], "acknowledge": True}).status_code == 400
    on = client.post("/api/mode", json={"mode": "interactive", "enabled": ["pfsense.wol.send"], "acknowledge": True}).json()
    assert on["mode"] == "interactive" and on["enabled"] == ["pfsense.wol.send"]
    from app.actions.mode import ModeStore

    assert ModeStore(layout.mode_file).read().allows("pfsense.wol.send")           # o Core lê o mesmo arquivo
    assert client.post("/api/mode/read-only").json()["mode"] == "read_only"
    assert not ModeStore(layout.mode_file).read().interactive
    assert client.post("/api/mode", json={"mode": "read_only", "enabled": ["pfsense.wol.send"]}).json()["enabled"] == []


def test_mode_cannot_be_changed_without_console_token_or_via_core_api(console):
    client, _, _ = console
    anonymous = TestClient(client.app, base_url=f"http://127.0.0.1:{PORT}")
    anonymous.headers.update({"X-Netra-Console": "1"})
    assert anonymous.post("/api/mode/read-only").status_code == 401
    assert anonymous.post("/api/mode", json={"mode": "interactive", "enabled": [], "acknowledge": True}).status_code == 401
    paths = [getattr(r, "path", "") for r in core_app.routes]
    assert not any("mode" in p for p in " ".join(paths).split())     # a API do Core não expõe rota de troca de modo


def test_action_key_is_separate_pinned_and_never_returned(console, tmp_path):
    client, layout, _ = console
    with FakeEquipment(tmp_path / "p", pfsense_routes(), header="X-API-Key") as pf:
        assert client.post("/api/integrations/pfsense/action-key", json={"secret": KEY}).status_code == 409   # leitura primeiro
        client.post("/api/integrations/pfsense/connect", json={"url": pf.url, "fingerprint": pf.fingerprint, "secret": KEY})
        bad = client.post("/api/integrations/pfsense/action-key", json={"secret": "ERRADA"})
        assert bad.status_code == 400 and "recusada" in bad.json()["error"]
        ok = client.post("/api/integrations/pfsense/action-key", json={"secret": KEY})
        assert ok.status_code == 200 and KEY not in ok.text
        vault = CredentialVault(layout.integrations)
        assert vault.names() == ["pfsense", "pfsense-actions"] and vault.get("pfsense-actions").pin == pf.fingerprint
        assert client.get("/api/mode").json()["credentials"] == {"unifi": False, "pfsense": True}
        assert client.delete("/api/integrations/pfsense/action-key").json() == {"removed": True}
        assert vault.names() == ["pfsense"]


# ---------- atualização ----------
def make_update_console(tmp_path):
    from tests.test_updater import setup_flow

    up, transport, events, install, clock, layout = setup_flow(tmp_path)
    engine = create_engine(layout.database_url)
    app = create_console_app(layout, TOKEN, FakeSupervisor(), engine, updater=up)
    app.state.port = PORT
    client = TestClient(app, base_url=f"http://127.0.0.1:{PORT}")
    client.cookies.set("netra_console", TOKEN)
    client.headers.update({"X-Netra-Console": "1"})
    return client, up, events, install, layout, engine


def test_update_endpoints_require_console_token_and_header(tmp_path):
    client, *_ = make_update_console(tmp_path)
    anonymous = TestClient(client.app, base_url=f"http://127.0.0.1:{PORT}")
    anonymous.headers.update({"X-Netra-Console": "1"})
    assert anonymous.get("/api/update").status_code == 401
    assert anonymous.post("/api/update/install").status_code == 401
    assert anonymous.post("/api/update/settings", json={"enabled": False}).status_code == 401
    bare = TestClient(client.app, base_url=f"http://127.0.0.1:{PORT}")
    bare.cookies.set("netra_console", TOKEN)
    assert bare.post("/api/update/install").status_code == 403           # sem o cabeçalho customizado: recusado


def test_update_flow_check_settings_and_install(tmp_path):
    client, up, events, install, layout, engine = make_update_console(tmp_path)
    before = client.get("/api/update").json()
    assert before["available"] is False and before["current"] == "0.2.0-experimental" and before["phase"] == "idle"
    checked = client.post("/api/update/check").json()
    assert checked["available"] and checked["latest"]["version"] == "0.2.1-experimental" and checked["can_install"] is True
    assert client.post("/api/update/settings", json={"enabled": False}).json()["enabled"] is False
    assert client.post("/api/update/settings", json={"enabled": True}).json()["enabled"] is True
    started = client.post("/api/update/install")
    assert started.status_code == 200 and started.json()["phase"] in ("downloading", "verifying", "installing", "restarting")
    up._thread.join(15)
    final = client.get("/api/update").json()
    assert final["phase"] == "restarting" and events["restart"] == [str(install / "netra-central"), "central"]
    assert client.post("/api/update/install").status_code == 409         # não instala duas vezes


def test_update_is_refused_while_an_equipment_action_is_running(tmp_path):
    from datetime import datetime, timezone

    from sqlalchemy.orm import Session

    from app.migrate import upgrade
    from app.models import ActionExecution

    client, up, events, install, layout, engine = make_update_console(tmp_path)
    upgrade(layout.database_url)
    client.post("/api/update/check")
    with Session(engine) as db:
        db.add(ActionExecution(action_id="pfsense.wol.send", target_id="x", target_label="x", status="executing",
                               idempotency_key="chave-de-idempotencia-xyz", trace_id="t", created_at=datetime.now(timezone.utc)))
        db.commit()
    refused = client.post("/api/update/install")
    assert refused.status_code == 409 and "ação em andamento" in refused.json()["error"]
    assert events["before"] == 0 and (install / "netra-central").read_bytes() == b"antigo"
