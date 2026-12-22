"""UniFi clássico: conta local somente leitura (login por sessão), contra um controlador falso com TLS real."""

import json
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import pytest

from app import tls_setup
from app.integrations.connect import compatibility_report, connect
from app.integrations.errors import CredentialRejected, IdentityChanged
from app.integrations.http import probe_fingerprint
from app.integrations.service import IntegrationService
from app.integrations.unifi_classic import ClassicSession, UnifiClassicAdapter, make_client, make_unifi
from app.integrations.vault import CredentialVault, Entry

USER, PASSWORD = "netra-leitura", "senha-sintetica-de-teste"


def rows(data):
    return {"meta": {"rc": "ok"}, "data": data}


DEVICES = [
    {"_id": "aa11", "mac": "00:11:22:33:44:55", "name": "SW-EXEMPLO", "model": "USW-24", "state": 1, "version": "7.1.0", "upgradable": True,
     "uptime": 86400, "system-stats": {"cpu": "12.5", "mem": "40"}},
    {"_id": "bb22", "mac": "00:11:22:33:44:66", "name": "AP-EXEMPLO", "model": "U6-Pro", "state": 0, "version": "6.6.0", "upgradable": False},
]
CLIENTS = [
    {"name": "notebook-exemplo", "ip": "192.0.2.21", "is_wired": False, "assoc_time": 1766300000, "ap_mac": "00:11:22:33:44:66", "mac": "AA:BB:CC:DD:EE:01"},
    {"hostname": "servidor-exemplo", "ip": "192.0.2.22", "is_wired": True, "sw_mac": "00:11:22:33:44:55", "mac": "AA:BB:CC:DD:EE:02"},
]
ROUTES = {
    "/api/self/sites": rows([{"name": "default", "desc": "Default"}]),
    "/api/s/default/stat/sysinfo": rows([{"version": "10.1.89"}]),
    "/api/s/default/stat/device": rows(DEVICES),
    "/api/s/default/stat/sta": rows(CLIENTS),
    "/api/s/default/stat/health": rows([{"subsystem": "wan"}]),
}


class FakeClassic:
    def __init__(self, tmp_path, require_2fa=False):
        self.logins, self.sessions, self.requests, self.require_2fa = 0, set(), [], require_2fa
        certificate = tls_setup.generate(tmp_path / "unifi-tls", ["127.0.0.1", "localhost"])
        self.fingerprint = tls_setup.fingerprint(certificate)
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _reply(self, status, body, cookie=None):
                raw = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                if cookie:
                    self.send_header("Set-Cookie", f"unifises={cookie}; Path=/; Secure; HttpOnly")
                self.end_headers()
                self.wfile.write(raw)

            def do_POST(self):
                path = urlsplit(self.path).path
                outer.requests.append(("POST", path))
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
                if path != "/api/login":
                    return self._reply(403, {"meta": {"rc": "error"}})
                if outer.require_2fa:
                    return self._reply(400, {"meta": {"rc": "error", "msg": "api.err.Ubic2faTokenRequired"}})
                if body.get("username") != USER or body.get("password") != PASSWORD:
                    return self._reply(400, {"meta": {"rc": "error", "msg": "api.err.Invalid"}})
                outer.logins += 1
                token = f"sessao{outer.logins}"
                outer.sessions.add(token)
                self._reply(200, rows([]), cookie=token)

            def do_GET(self):
                path = urlsplit(self.path).path
                outer.requests.append(("GET", path))
                cookie = self.headers.get("Cookie", "")
                if not any(f"unifises={s}" == part.strip() for s in outer.sessions for part in cookie.split(";")):
                    return self._reply(401, {"meta": {"rc": "error", "msg": "api.err.LoginRequired"}})
                if path not in ROUTES:
                    return self._reply(404, {"meta": {"rc": "error"}})
                self._reply(200, ROUTES[path])

        class Server(ThreadingHTTPServer):
            def handle_error(self, request, client_address):
                pass

        self.server = Server(("127.0.0.1", 0), Handler)
        context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(tmp_path / "unifi-tls" / tls_setup.CERT_NAME, tmp_path / "unifi-tls" / tls_setup.KEY_NAME)
        self.server.socket = context.wrap_socket(self.server.socket, server_side=True)
        self.url = f"https://127.0.0.1:{self.server.server_address[1]}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()


def session(lab, password=PASSWORD, pin=True):
    return ClassicSession(lab.url, username=USER, password=password, pin=lab.fingerprint if pin else None)


def test_login_then_read_only_traffic_and_lists_are_mapped(tmp_path):
    with FakeClassic(tmp_path) as lab:
        adapter = UnifiClassicAdapter(session(lab))
        assert adapter.detect() == "10.1.89" and adapter.base == "classic"
        overview = adapter.overview()
        assert overview["site"] == {"id": "default", "name": "Default"} and overview["devices_total"] == 2
        sw, ap = overview["devices"]
        assert (sw["name"], sw["state"], sw["firmware"], sw["firmware_updatable"], sw["cpu_percent"], sw["memory_percent"], sw["uptime_seconds"]) == \
            ("SW-EXEMPLO", "online", "7.1.0", True, 12.5, 40.0, 86400.0)
        assert ap["state"] == "offline" and ap["cpu_percent"] is None                       # sem informação, nunca inventado
        assert overview["clients"] == {"total": 2, "wired": 1, "wireless": 1, "other": 0}
        clients = adapter.clients()
        assert {c["name"] for c in clients} == {"notebook-exemplo", "servidor-exemplo"}
        assert next(c for c in clients if c["type"] == "wireless")["uplink"] == "AP-EXEMPLO"
        assert "mac" not in json.dumps(clients).lower() and "AA:BB" not in json.dumps(clients)   # minimização de dados
        assert lab.logins == 1                                                               # uma sessão para todas as leituras
        assert [r for r in lab.requests if r[0] == "POST"] == [("POST", "/api/login")]      # única escrita possível: o login
        assert adapter.find_device("default", "aa11") is None                              # ações exigem a Integration API


def test_wrong_password_2fa_account_and_changed_identity_are_refused(tmp_path):
    with FakeClassic(tmp_path) as lab:
        with pytest.raises(CredentialRejected, match="LOCAL"):
            UnifiClassicAdapter(session(lab, password="errada")).detect()
        assert lab.logins == 0
    with FakeClassic(tmp_path / "b", require_2fa=True) as lab2:
        with pytest.raises(CredentialRejected, match="2FA"):
            UnifiClassicAdapter(session(lab2)).detect()
    with FakeClassic(tmp_path / "c") as lab3:
        bad = ClassicSession(lab3.url, username=USER, password=PASSWORD, pin="AA:" * 31 + "AA")
        with pytest.raises(IdentityChanged):
            UnifiClassicAdapter(bad).detect()
        assert lab3.requests == []                                                           # usuário e senha NÃO foram enviados


def test_expired_session_is_renewed_once(tmp_path):
    with FakeClassic(tmp_path) as lab:
        adapter = UnifiClassicAdapter(session(lab))
        adapter.detect()
        lab.sessions.clear()                                                                 # o controlador "esquece" a sessão
        assert adapter.overview()["devices_total"] == 2 and lab.logins == 2


def test_connect_stores_a_local_account_and_service_reads_it(tmp_path):
    with FakeClassic(tmp_path / "lab") as lab:
        vault = CredentialVault(tmp_path / "vault")
        pin = probe_fingerprint(lab.url)
        version, notes = connect(vault, "unifi", lab.url, PASSWORD, confirmed_pin=pin, username=USER)
        assert version == "10.1.89" and any("conta local" in n for n in notes)
        entry = vault.get("unifi")
        assert entry.options["auth"] == "classic" and entry.options["username"] == USER and entry.secret == PASSWORD
        assert PASSWORD.encode() not in (tmp_path / "vault" / "vault.enc").read_bytes()
        service = IntegrationService(vault)
        result = service.overview("unifi")
        assert result["state"] == "connected" and result["version"] == "10.1.89" and result["data"]["devices_total"] == 2
        assert service.clients()["data"][0]["name"]
        report = compatibility_report(entry, "unifi")
        assert [r["result"] for r in report["endpoints"]] == ["ok"] * 5
        assert PASSWORD not in json.dumps(report)
        with pytest.raises(ValueError):
            connect(vault, "pfsense", lab.url, PASSWORD, confirmed_pin=pin, username=USER)   # conta local só para o UniFi
        with pytest.raises(CredentialRejected):
            connect(CredentialVault(tmp_path / "v2"), "unifi", lab.url, "errada", confirmed_pin=pin, username=USER)
        assert CredentialVault(tmp_path / "v2").get("unifi") is None                       # falha não salva nada


def test_factories_pick_the_right_client_and_adapter():
    classic = Entry("unifi", "https://192.0.2.1", None, PASSWORD, {"auth": "classic", "username": USER})
    assert isinstance(make_client(classic, 3.0), ClassicSession) and isinstance(make_unifi(make_client(classic, 3.0), classic), UnifiClassicAdapter)
    key = Entry("unifi", "https://192.0.2.1", None, "CHAVE", {})
    assert not isinstance(make_client(key, 3.0), ClassicSession)
    with pytest.raises(ValueError):
        ClassicSession("https://192.0.2.1", username="", password="x", pin=None)
    with pytest.raises(ValueError):
        ClassicSession("https://192.0.2.1", username="u", password="a\nb", pin=None)
