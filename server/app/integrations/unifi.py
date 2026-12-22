"""Adaptador UniFi Network (Integration API oficial), somente leitura.

Os nomes de campos seguem a documentação pública; campos ausentes ou inesperados viram ``None`` ("sem
informação"), nunca valores inventados. A API varia por versão do aplicativo: 404 significa "não suportado".
"""

import re
import time
from datetime import datetime, timezone
from typing import Any

from app.integrations.errors import BadResponse, IntegrationError, NotSupported
from app.integrations.http import ReadOnlyClient

# Console UniFi OS usa /proxy/network/integration; servidor próprio costuma usar /integration (a confirmar).
BASE_PATHS = ("/proxy/network/integration", "/integration")
PAGE = 200
MAX_ITEMS = 1000
MAX_STATS_DEVICES = 30
STATS_BUDGET_SECONDS = 8.0
_STATE = {"ONLINE": "online", "OFFLINE": "offline"}
_UUID = re.compile(r"[0-9A-Fa-f-]{8,64}\Z")


def _text(value: Any, limit: int = 120) -> str | None:
    return value[:limit] if isinstance(value, str) and value else None


def _number(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def device_state(value: Any) -> str:
    if not isinstance(value, str):
        return "unknown"
    return _STATE.get(value.upper(), "other")


class UnifiAdapter:
    def __init__(self, client: ReadOnlyClient, site: str | None = None, base: str | None = None):
        self._client = client
        self._site_option = site
        self._base = base

    @property
    def base(self) -> str | None:
        return self._base

    def _get(self, path: str, params: dict | None = None) -> Any:
        if self._base is None:
            raise IntegrationError("Detecte a versão antes de consultar.")
        return self._client.get_json(self._base + path, params)

    def detect(self) -> str | None:
        """Descobre o prefixo da API e devolve a versão do aplicativo (ou ``None`` se não informada)."""
        last: Exception | None = None
        for base in ([self._base] if self._base else list(BASE_PATHS)):
            try:
                info = self._client.get_json(base + "/v1/info")
            except NotSupported as error:
                last = error
                continue
            self._base = base
            return _text(info.get("applicationVersion"), 40) if isinstance(info, dict) else None
        raise last or NotSupported("API de integração não encontrada.")

    def _paged(self, path: str) -> list[dict]:
        items: list[dict] = []
        offset = 0
        while len(items) < MAX_ITEMS:
            page = self._get(path, {"offset": offset, "limit": PAGE})
            if not isinstance(page, dict) or not isinstance(page.get("data"), list):
                raise BadResponse("Lista em formato inesperado.")
            data = [row for row in page["data"] if isinstance(row, dict)]
            items.extend(data)
            total = page.get("totalCount")
            offset += len(page["data"])
            if not page["data"] or (isinstance(total, int) and offset >= total) or (not isinstance(total, int) and len(page["data"]) < PAGE):
                break
        return items[:MAX_ITEMS]

    def site(self) -> dict:
        sites = self._paged("/v1/sites")
        if not sites:
            raise BadResponse("Nenhum site encontrado.")
        wanted = self._site_option
        chosen = next((s for s in sites if wanted and wanted in (s.get("id"), s.get("internalReference"), s.get("name"))), None)
        chosen = chosen or next((s for s in sites if s.get("internalReference") == "default"), sites[0])
        site_id = chosen.get("id")
        if not isinstance(site_id, str) or not _UUID.fullmatch(site_id):
            raise BadResponse("Identificador de site inválido.")
        return {"id": site_id, "name": _text(chosen.get("name")) or "Site"}

    def _stats(self, site_id: str, device_id: str) -> dict:
        try:
            stats = self._get(f"/v1/sites/{site_id}/devices/{device_id}/statistics/latest")
        except NotSupported:
            return {}
        return stats if isinstance(stats, dict) else {}

    def find_device(self, site_id: str, device_id: str) -> dict | None:
        """Dispositivo pelo id (ou ``None``), com estado e uptime atuais."""
        if not _UUID.fullmatch(device_id):
            return None
        try:
            row = self._get(f"/v1/sites/{site_id}/devices/{device_id}")
        except NotSupported:
            return None
        if not isinstance(row, dict):
            raise BadResponse("Dispositivo em formato inesperado.")
        stats = self._stats(site_id, device_id)
        return {"id": device_id, "name": _text(row.get("name")) or _text(row.get("model")) or "Dispositivo",
                "state": device_state(row.get("state")), "uptime_seconds": _number(stats.get("uptimeSec"))}

    def overview(self) -> dict:
        site = self.site()
        raw_devices = self._paged(f"/v1/sites/{site['id']}/devices")
        started = time.monotonic()
        devices = []
        for index, row in enumerate(raw_devices):
            device_id = row.get("id")
            stats: dict = {}
            if isinstance(device_id, str) and _UUID.fullmatch(device_id) and index < MAX_STATS_DEVICES \
                    and time.monotonic() - started < STATS_BUDGET_SECONDS:
                stats = self._stats(site["id"], device_id)
            devices.append({
                "id": device_id if isinstance(device_id, str) else None,
                "name": _text(row.get("name")) or _text(row.get("model")) or "Dispositivo",
                "model": _text(row.get("model")),
                "state": device_state(row.get("state")),
                "firmware": _text(row.get("firmwareVersion"), 40),
                "firmware_updatable": row.get("firmwareUpdatable") if isinstance(row.get("firmwareUpdatable"), bool) else None,
                "uptime_seconds": _number(stats.get("uptimeSec")),
                "cpu_percent": _number(stats.get("cpuUtilizationPct")),
                "memory_percent": _number(stats.get("memoryUtilizationPct")),
            })
        clients = self._paged(f"/v1/sites/{site['id']}/clients")
        wired = sum(1 for c in clients if str(c.get("type", "")).upper() == "WIRED")
        wireless = sum(1 for c in clients if str(c.get("type", "")).upper() == "WIRELESS")
        return {
            "site": site, "devices": devices, "devices_total": len(raw_devices),
            "clients": {"total": len(clients), "wired": wired, "wireless": wireless, "other": len(clients) - wired - wireless},
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
        }

    def clients(self) -> list[dict]:
        """Clientes conectados **sem MAC** (minimização de dados pessoais)."""
        site = self.site()
        names = {d.get("id"): _text(d.get("name")) for d in self._paged(f"/v1/sites/{site['id']}/devices")}
        rows = []
        for row in self._paged(f"/v1/sites/{site['id']}/clients"):
            rows.append({
                "name": _text(row.get("name")) or "Sem nome",
                "type": {"WIRED": "wired", "WIRELESS": "wireless"}.get(str(row.get("type", "")).upper(), "other"),
                "ip_address": _text(row.get("ipAddress"), 45),
                "connected_at": _text(row.get("connectedAt"), 40),
                "uplink": names.get(row.get("uplinkDeviceId")),
            })
        return rows
