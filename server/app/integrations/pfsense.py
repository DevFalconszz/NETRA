"""Adaptador pfSense somente leitura, via a API REST do pacote pfrest (v2) instalada pelo operador.

O pacote é de terceiros e está em modo de manutenção; o adaptador fica atrás desta interface para que uma API
nativa futura possa substituí-lo. Nomes de campos seguem a documentação pública e podem diferir por versão:
valores não reconhecidos viram ``None`` ("sem informação").
"""

import re
from datetime import datetime, timezone
from typing import Any

from app.integrations.errors import BadResponse
from app.integrations.http import ReadOnlyClient

MAX_ROWS = 64
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
_UNITS = (("day", 86400), ("hour", 3600), ("minute", 60), ("second", 1))


def number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        match = _NUMBER.search(value)
        return float(match.group()) if match else None
    return None


def uptime_seconds(value: Any) -> float | None:
    """Aceita segundos numéricos ou texto como ``1 Day 02 Hours 03 Minutes 04 Seconds``."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    if not isinstance(value, str):
        return None
    total, found = 0.0, False
    for unit, factor in _UNITS:
        match = re.search(rf"(\d+)\s*{unit}", value, re.IGNORECASE)
        if match:
            total += int(match.group(1)) * factor
            found = True
    return total if found else number(value)


def _text(value: Any, limit: int = 80) -> str | None:
    return value[:limit] if isinstance(value, str) and value else None


def gateway_status(value: Any) -> str:
    text = str(value or "").lower()
    if text in ("online", "none", "up"):
        return "online"
    if text in ("down", "offline", "force_down"):
        return "down"
    if text in ("loss", "delay", "highloss", "highdelay", "highlossdelay"):
        return "degraded"
    return "unknown"


class PfSenseAdapter:
    def __init__(self, client: ReadOnlyClient):
        self._client = client

    def _data(self, path: str) -> Any:
        body = self._client.get_json(path)
        if not isinstance(body, dict) or "data" not in body or body.get("code", 200) != 200:
            raise BadResponse("Resposta fora do formato esperado.")
        return body["data"]

    def _rows(self, path: str) -> list[dict]:
        data = self._data(path)
        if not isinstance(data, list):
            raise BadResponse("Lista em formato inesperado.")
        return [row for row in data if isinstance(row, dict)][:MAX_ROWS]

    def detect(self) -> str | None:
        data = self._data("/api/v2/system/version")
        if isinstance(data, dict):
            return _text(data.get("version"), 40)
        return None

    def gateways(self) -> list[dict]:
        return [{
            "name": _text(row.get("name")) or "Gateway",
            "status": gateway_status(row.get("status")),
            "latency_ms": number(row.get("delay")),
            "loss_percent": number(row.get("loss")),
            "jitter_ms": number(row.get("stddev")),
        } for row in self._rows("/api/v2/status/gateways")]

    def system(self) -> dict:
        data = self._data("/api/v2/status/system")
        if not isinstance(data, dict):
            raise BadResponse("Resposta de sistema inesperada.")
        load = data.get("cpu_load_avg")
        return {
            "platform": _text(data.get("platform")),
            "cpu_percent": number(data.get("cpu_usage")),
            "load_average": number(load[0]) if isinstance(load, list) and load else None,
            "memory_percent": number(data.get("mem_usage")),
            "disk_percent": number(data.get("disk_usage")),
            "temperature_c": number(data.get("temp_c")),
            "uptime_seconds": uptime_seconds(data.get("uptime")),
        }

    def interfaces(self) -> list[dict]:
        rows = []
        for row in self._rows("/api/v2/status/interfaces"):
            errors = [number(row.get("inerrs")), number(row.get("outerrs"))]
            rows.append({
                "name": _text(row.get("descr")) or _text(row.get("name")) or "Interface",
                "status": "up" if str(row.get("status", "")).lower() == "up" else "down",
                "in_bytes": number(row.get("inbytes")),
                "out_bytes": number(row.get("outbytes")),
                "errors": sum(v for v in errors if v is not None) if any(v is not None for v in errors) else None,
            })
        return rows

    def services(self) -> list[dict]:
        return [{
            "name": _text(row.get("name")) or "serviço",
            "enabled": row.get("enabled") if isinstance(row.get("enabled"), bool) else None,
            "running": row.get("status") if isinstance(row.get("status"), bool) else None,
        } for row in self._rows("/api/v2/status/services")]

    def overview(self) -> dict:
        return {
            "system": self.system(), "gateways": self.gateways(), "interfaces": self.interfaces(),
            "services": self.services(), "retrieved_at": datetime.now(timezone.utc).isoformat(),
        }
