"""UniFi Network **clássico**: conta local somente leitura (sem chave de API).

O aplicativo Network instalado por conta própria (porta 8443) não oferece chaves de API; a alternativa persistente e
sem 2FA é uma **conta local com o papel Somente leitura**. Princípios (todos testados):
- o único pedido de escrita possível é o login, e só em ``/api/login`` (a sessão é só um cookie na memória);
- depois do login, apenas ``GET`` em caminhos de leitura (``stat/*`` e ``self/sites``);
- a identidade do servidor continua fixada (SHA-256 da chave pública) antes de enviar usuário e senha;
- campos ausentes viram ``None``; MACs nunca saem do adaptador.
"""

import re
from datetime import datetime, timezone
from typing import Any

from app.integrations.errors import BadResponse, CredentialRejected, IntegrationError, NotSupported
from app.integrations.http import PinnedHttp
from app.integrations.unifi import UnifiAdapter, _number, _text

_SITE = re.compile(r"[A-Za-z0-9_-]{1,40}\Z")
_COOKIE = re.compile(r"(unifises|csrf_token|TOKEN)=([A-Za-z0-9._\-]{1,4096})")
MAX_ITEMS = 2000


class ClassicSession(PinnedHttp):
    """Sessão de leitura: login único (renovado se expirar) e ``GET``. Não existe método de escrita além do login."""

    def __init__(self, base_url: str, *, username: str, password: str, pin: str | None, timeout: float = 6.0):
        super().__init__(base_url, header=("X-Netra-Client", "core"), pin=pin, timeout=timeout)
        if not username or not password or len(username) > 120 or any(c in username + password for c in "\r\n"):
            raise ValueError("Usuário ou senha inválidos.")
        self._login_body = {"username": username, "password": password, "remember": False}

    def _login(self) -> None:
        self._extra.pop("Cookie", None)
        try:
            self._send("POST", "/api/login", body=self._login_body)
        except BadResponse:   # o controlador responde 400 a senha errada e a conta que exige 2FA
            raise CredentialRejected("Login recusado: confira usuário e senha e use uma conta LOCAL (sem 2FA).") from None
        cookies = {name: value for name, value in (m.groups() for header in self._set_cookies for m in [_COOKIE.match(header)] if m)}
        if "unifises" not in cookies:
            raise CredentialRejected("O controlador não abriu uma sessão.")
        self._extra["Cookie"] = "; ".join(f"{k}={v}" for k, v in cookies.items())

    def get_json(self, path: str, params: dict | None = None) -> Any:
        if "Cookie" not in self._extra:
            self._login()
        try:
            return self._send("GET", path, params)
        except CredentialRejected:   # sessão expirada: entra de novo uma vez
            self._login()
            return self._send("GET", path, params)


def _list(body: Any) -> list[dict]:
    if not isinstance(body, dict) or not isinstance(body.get("data"), list):
        raise BadResponse("Lista em formato inesperado.")
    return [row for row in body["data"][:MAX_ITEMS] if isinstance(row, dict)]


class UnifiClassicAdapter:
    """Mesma interface de ``UnifiAdapter`` (``detect``, ``overview``, ``clients``), lendo a API clássica."""

    base = "classic"

    def __init__(self, client: ClassicSession, site: str | None = None):
        self._client, self._site_option, self._short = client, site, None

    def _get(self, path: str) -> Any:
        return self._client.get_json(path)

    def _site(self) -> tuple[str, str]:
        if self._short:
            return self._short, self._name
        sites = _list(self._get("/api/self/sites"))
        wanted = self._site_option
        chosen = next((s for s in sites if wanted and wanted in (s.get("name"), s.get("desc"))), None)
        chosen = chosen or next((s for s in sites if s.get("name") == "default"), sites[0] if sites else None)
        if not chosen or not isinstance(chosen.get("name"), str) or not _SITE.fullmatch(chosen["name"]):
            raise BadResponse("Nenhum site utilizável.")
        self._short, self._name = chosen["name"], _text(chosen.get("desc")) or chosen["name"]
        return self._short, self._name

    def detect(self) -> str | None:
        short, _ = self._site()
        rows = _list(self._get(f"/api/s/{short}/stat/sysinfo"))
        return _text(rows[0].get("version"), 40) if rows else None

    def find_device(self, site_id: str, device_id: str) -> dict | None:
        return None   # ações em dispositivos exigem a Integration API; a conta somente leitura não as executa

    @staticmethod
    def _state(value: Any) -> str:
        return {1: "online", 0: "offline"}.get(value, "other") if isinstance(value, int) and not isinstance(value, bool) else "unknown"

    def overview(self) -> dict:
        short, name = self._site()
        raw = _list(self._get(f"/api/s/{short}/stat/device"))
        devices = []
        for row in raw:
            stats = row.get("system-stats") if isinstance(row.get("system-stats"), dict) else {}
            devices.append({
                "id": _text(row.get("_id"), 64), "name": _text(row.get("name")) or _text(row.get("model")) or "Dispositivo",
                "model": _text(row.get("model")), "state": self._state(row.get("state")),
                "firmware": _text(row.get("version"), 40),
                "firmware_updatable": row.get("upgradable") if isinstance(row.get("upgradable"), bool) else None,
                "uptime_seconds": _number(row.get("uptime")),
                "cpu_percent": _number(float(stats["cpu"])) if isinstance(stats.get("cpu"), (str, int, float)) and str(stats.get("cpu")).replace(".", "", 1).isdigit() else None,
                "memory_percent": _number(float(stats["mem"])) if isinstance(stats.get("mem"), (str, int, float)) and str(stats.get("mem")).replace(".", "", 1).isdigit() else None,
            })
        clients = _list(self._get(f"/api/s/{short}/stat/sta"))
        wired = sum(1 for c in clients if c.get("is_wired") is True)
        wireless = sum(1 for c in clients if c.get("is_wired") is False)
        return {"site": {"id": short, "name": name}, "devices": devices, "devices_total": len(raw),
                "clients": {"total": len(clients), "wired": wired, "wireless": wireless, "other": len(clients) - wired - wireless},
                "retrieved_at": datetime.now(timezone.utc).isoformat()}

    def clients(self) -> list[dict]:
        """Clientes conectados **sem MAC** (minimização de dados pessoais)."""
        short, _ = self._site()
        names = {d.get("mac"): _text(d.get("name")) for d in _list(self._get(f"/api/s/{short}/stat/device")) if isinstance(d.get("mac"), str)}
        rows = []
        for row in _list(self._get(f"/api/s/{short}/stat/sta")):
            wired = row.get("is_wired")
            rows.append({
                "name": _text(row.get("name")) or _text(row.get("hostname")) or "Sem nome",
                "type": "wired" if wired is True else "wireless" if wired is False else "other",
                "ip_address": _text(row.get("ip"), 45),
                "connected_at": datetime.fromtimestamp(row["assoc_time"], timezone.utc).isoformat() if isinstance(row.get("assoc_time"), (int, float)) and row["assoc_time"] > 0 else None,
                "uplink": names.get(row.get("sw_mac") if wired else row.get("ap_mac")),
            })
        return rows


def make_unifi(client, entry) -> "UnifiAdapter | UnifiClassicAdapter":
    """Adaptador certo para a credencial guardada (chave de API ou conta local)."""
    if entry.options.get("auth") == "classic":
        return UnifiClassicAdapter(client, site=entry.options.get("site"))
    return UnifiAdapter(client, site=entry.options.get("site"), base=entry.options.get("base"))


def make_client(entry, timeout: float):
    """Cliente certo: sessão (conta local) ou cabeçalho de chave (somente ``GET``)."""
    from app.integrations.http import ReadOnlyClient

    if entry.kind == "unifi" and entry.options.get("auth") == "classic":
        return ClassicSession(entry.url, username=entry.options.get("username", ""), password=entry.secret, pin=entry.pin, timeout=timeout)
    header = "X-API-KEY" if entry.kind == "unifi" else "X-API-Key"
    return ReadOnlyClient(entry.url, header=(header, entry.secret), pin=entry.pin, timeout=timeout)


__all__ = ["ClassicSession", "UnifiClassicAdapter", "make_client", "make_unifi", "IntegrationError", "NotSupported"]
