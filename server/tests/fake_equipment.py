"""Servidor HTTPS falso (certificado autoassinado real) que imita as APIs do UniFi e do pfSense com dados sintéticos."""

import json
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from app import tls_setup

KEY = "CHAVE-FALSA-DE-TESTE-123"
SITE = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
DEV1, DEV2 = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "cccccccc-cccc-4ccc-8ccc-cccccccccccc"


def page(rows, query, size=None):
    offset = int(query.get("offset", ["0"])[0])
    size = size or int(query.get("limit", ["200"])[0])
    chunk = rows[offset:offset + size]
    return {"offset": offset, "limit": size, "count": len(chunk), "totalCount": len(rows), "data": chunk}


def unifi_routes(base="/proxy/network/integration", page_size=None):
    devices = [
        {"id": DEV1, "name": "SW-CORE-EXEMPLO", "model": "USW-24", "state": "ONLINE", "firmwareVersion": "7.1.0", "firmwareUpdatable": True,
         "macAddress": "00:11:22:33:44:55"},
        {"id": DEV2, "name": "AP-SALA-EXEMPLO", "model": "U6-Pro", "state": "OFFLINE", "firmwareVersion": "6.6.0", "firmwareUpdatable": False},
    ]
    clients = [
        {"id": "d1", "name": "notebook-exemplo", "type": "WIRELESS", "ipAddress": "192.0.2.21", "connectedAt": "2026-12-21T10:00:00Z", "uplinkDeviceId": DEV2,
         "macAddress": "AA:BB:CC:DD:EE:01"},
        {"id": "d2", "name": "servidor-exemplo", "type": "WIRED", "ipAddress": "192.0.2.22", "connectedAt": "2026-12-20T10:00:00Z", "uplinkDeviceId": DEV1,
         "macAddress": "AA:BB:CC:DD:EE:02"},
        {"id": "d3", "name": "", "type": "VPN", "ipAddress": None, "connectedAt": None, "uplinkDeviceId": None},
    ]
    return {
        f"{base}/v1/info": lambda q: {"applicationVersion": "10.1.78"},
        f"{base}/v1/sites": lambda q: page([{"id": SITE, "internalReference": "default", "name": "Default"}], q),
        f"{base}/v1/sites/{SITE}/devices": lambda q: page(devices, q, page_size),
        f"{base}/v1/sites/{SITE}/devices/{DEV1}/statistics/latest": lambda q: {"uptimeSec": 86400, "cpuUtilizationPct": 12.5, "memoryUtilizationPct": 40},
        f"{base}/v1/sites/{SITE}/clients": lambda q: page(clients, q, page_size),
    }


def pfsense_routes():
    def ok(data):
        return lambda q: {"code": 200, "status": "ok", "response_id": "SUCCESS", "message": "", "data": data}

    return {
        "/api/v2/system/version": ok({"version": "2.9.2", "patch": "0"}),
        "/api/v2/status/system": ok({"platform": "pfSense", "cpu_usage": 7, "cpu_load_avg": [0.31, 0.2, 0.1], "mem_usage": 22.5,
                                    "disk_usage": 11, "temp_c": 41.0, "uptime": "1 Day 02 Hours 03 Minutes 04 Seconds"}),
        "/api/v2/status/gateways": ok([
            {"name": "WAN_EXEMPLO", "status": "online", "delay": "16.2ms", "stddev": "0.4ms", "loss": "0.0%"},
            {"name": "WAN2_EXEMPLO", "status": "down", "delay": "~", "stddev": "~", "loss": "100%"},
        ]),
        "/api/v2/status/interfaces": ok([
            {"name": "igb0", "descr": "WAN", "status": "up", "inbytes": 1000, "outbytes": 2000, "inerrs": 1, "outerrs": 2},
            {"name": "igb1", "descr": "LAN", "status": "no carrier", "inbytes": 0, "outbytes": 0},
        ]),
        "/api/v2/status/services": ok([{"name": "dhcpd", "enabled": True, "status": True}, {"name": "unbound", "enabled": True, "status": False}]),
    }


class FakeEquipment:
    def __init__(self, tmp_path, routes, header="X-API-KEY", key=KEY, post_routes=None):
        self.routes, self.header, self.key = routes, header, key
        self.post_routes = post_routes or {}
        self.posts: list[tuple[str, dict]] = []   # escritas aceitas (caminho, corpo)
        self.requests: list[tuple[str, str]] = []   # (método, caminho) de pedidos que chegaram a ser lidos
        self.unauthenticated = 0
        certificate = tls_setup.generate(tmp_path / "equip-tls", ["127.0.0.1", "localhost"])
        self.fingerprint = tls_setup.fingerprint(certificate)
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _serve(self):
                url = urlsplit(self.path)
                outer.requests.append((self.command, url.path))
                if self.command == "POST" and url.path in outer.post_routes:
                    if self.headers.get(outer.header) != outer.key:
                        outer.unauthenticated += 1
                        return self._reply(401, {"error": "não autorizado"})
                    size = int(self.headers.get("Content-Length", "0"))
                    body = json.loads(self.rfile.read(size) or b"{}")
                    outer.posts.append((url.path, body))
                    status, payload = outer.post_routes[url.path](body)
                    return self._reply(status, payload)
                if self.command != "GET":
                    return self._reply(405, {"error": "somente leitura"})
                if self.headers.get(outer.header) != outer.key:
                    outer.unauthenticated += 1
                    return self._reply(401, {"error": "não autorizado"})
                route = outer.routes.get(url.path)
                if route is None:
                    return self._reply(404, {"error": "não encontrado"})
                return self._reply(200, route(parse_qs(url.query)))

            def _reply(self, status, body):
                raw = json.dumps(body).encode() if status != 204 else b""
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = _serve

        class Server(ThreadingHTTPServer):
            def handle_error(self, request, client_address):
                pass  # handshake interrompido pelo cliente (ex.: identidade recusada) é esperado nos testes

        self.server = Server(("127.0.0.1", 0), Handler)
        context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(tmp_path / "equip-tls" / tls_setup.CERT_NAME, tmp_path / "equip-tls" / tls_setup.KEY_NAME)
        self.server.socket = context.wrap_socket(self.server.socket, server_side=True)
        self.url = f"https://127.0.0.1:{self.server.server_address[1]}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()


class UnifiLab:
    """Estado do UniFi falso: depois do RESTART o dispositivo cai uma vez e volta com uptime baixo."""

    def __init__(self, base="/proxy/network/integration"):
        self.base, self.restarted, self.polls = base, False, 0
        self.power_cycles: list[str] = []

    def routes(self):
        routes = unifi_routes(self.base)
        dev = f"{self.base}/v1/sites/{SITE}/devices/{DEV1}"

        def detail(q):
            if self.restarted:
                self.polls += 1
            offline = self.restarted and self.polls == 1
            return {"id": DEV1, "name": "SW-CORE-EXEMPLO", "model": "USW-24", "state": "OFFLINE" if offline else "ONLINE"}

        def stats(q):
            return {"uptimeSec": 7 if self.restarted else 86400, "cpuUtilizationPct": 5, "memoryUtilizationPct": 30}

        routes[dev] = detail
        routes[dev + "/statistics/latest"] = stats
        return routes

    def post_routes(self):
        dev = f"{self.base}/v1/sites/{SITE}/devices/{DEV1}"

        def restart(body):
            if body != {"action": "RESTART"}:
                return 400, {"error": "corpo"}
            self.restarted = True
            return 200, {}

        def power(body):
            self.power_cycles.append(body.get("action", ""))
            return 200, {}

        return {dev + "/actions": restart, dev + "/interfaces/ports/3/actions": power}


class PfLab:
    def __init__(self):
        self.running = False
        self.wol: list[dict] = []
        self.rebooted = False
        self.reboot_polls = 0

    def routes(self):
        routes = pfsense_routes()

        def services(q):
            return {"code": 200, "status": "ok", "data": [{"name": "dhcpd", "enabled": True, "status": True},
                                                          {"name": "unbound", "enabled": True, "status": self.running}]}

        def version(q):
            if self.rebooted:
                self.reboot_polls += 1
                if self.reboot_polls == 1:
                    raise ConnectionError   # derruba a conexão como um firewall reiniciando
            return {"code": 200, "status": "ok", "data": {"version": "2.9.2"}}

        routes["/api/v2/status/services"] = services
        routes["/api/v2/system/version"] = version
        return routes

    def post_routes(self):
        def service(body):
            if body == {"name": "unbound", "action": "restart"}:
                self.running = True
                return 200, {"code": 200}
            return 400, {"error": "corpo"}

        def wol(body):
            self.wol.append(body)
            return 200, {"code": 200}

        def reboot(body):
            self.rebooted = True
            return 200, {"code": 200}

        return {"/api/v2/status/service": service, "/api/v2/services/wake_on_lan/send": wol, "/api/v2/diagnostics/reboot": reboot}
