"""Leitura de integrações com cache curto, estados explícitos e isolamento de falhas.

Uma integração fora do ar ou com credencial recusada nunca derruba as demais. Falhas ficam em cache negativo (mais
longo para credencial recusada ou identidade alterada) para não martelar o equipamento nem bloquear a conta.
"""

import threading
import time
from collections import defaultdict
from collections.abc import Callable
from datetime import datetime, timezone

from app.integrations.errors import IntegrationError
from app.integrations.http import ReadOnlyClient
from app.integrations.pfsense import PfSenseAdapter
from app.integrations.unifi import UnifiAdapter
from app.integrations.vault import KINDS, CredentialVault, Entry, VaultError

NEGATIVE_SECONDS = {"credential_rejected": 60.0, "identity_changed": 60.0}
DEFAULT_NEGATIVE = 10.0


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class IntegrationService:
    def __init__(self, vault: CredentialVault, *, timeout: float = 6.0, cache_seconds: float = 20.0,
                 clock: Callable[[], float] = time.monotonic):
        self._vault, self._timeout, self._ttl, self._clock = vault, timeout, cache_seconds, clock
        self._cache: dict[str, tuple[float, dict]] = {}
        self._locks: dict[str, threading.Lock] = defaultdict(threading.Lock)

    def _client(self, entry: Entry) -> ReadOnlyClient:
        header = "X-API-KEY" if entry.kind == "unifi" else "X-API-Key"
        return ReadOnlyClient(entry.url, header=(header, entry.secret), pin=entry.pin, timeout=self._timeout)

    def _result(self, name: str, state: str, version: str | None = None, data: dict | list | None = None) -> dict:
        return {"name": name, "state": state, "version": version, "retrieved_at": _now(), "data": data}

    def _run(self, name: str, key: str, produce: Callable[[Entry, ReadOnlyClient], tuple[str | None, dict | list]]) -> dict:
        with self._locks[key]:
            cached = self._cache.get(key)
            if cached and self._clock() < cached[0]:
                return cached[1]
            try:
                entry = self._vault.get(name)
            except VaultError:
                result, ttl = self._result(name, "vault_error"), DEFAULT_NEGATIVE
            else:
                if entry is None:
                    result, ttl = self._result(name, "not_configured"), DEFAULT_NEGATIVE
                else:
                    try:
                        version, data = produce(entry, self._client(entry))
                        result, ttl = self._result(name, "connected", version, data), self._ttl
                    except IntegrationError as error:
                        result, ttl = self._result(name, error.state), NEGATIVE_SECONDS.get(error.state, DEFAULT_NEGATIVE)
                    except (ValueError, KeyError, TypeError):
                        result, ttl = self._result(name, "bad_response"), DEFAULT_NEGATIVE
            self._cache[key] = (self._clock() + ttl, result)
            return result

    # ---- consultas ----
    def overview(self, name: str) -> dict:
        def produce(entry: Entry, client: ReadOnlyClient):
            if entry.kind == "unifi":
                adapter = UnifiAdapter(client, site=entry.options.get("site"), base=entry.options.get("base"))
                version = adapter.detect()
                return version, adapter.overview()
            adapter = PfSenseAdapter(client)
            version = adapter.detect()
            return version, adapter.overview()

        if name not in KINDS:
            raise KeyError(name)
        return self._run(name, f"overview:{name}", produce)

    def clients(self) -> dict:
        def produce(entry: Entry, client: ReadOnlyClient):
            adapter = UnifiAdapter(client, site=entry.options.get("site"), base=entry.options.get("base"))
            version = adapter.detect()
            return version, adapter.clients()

        return self._run("unifi", "clients:unifi", produce)

    def states(self) -> list[dict]:
        rows = []
        for name in KINDS:
            result = self.overview(name)
            rows.append({"name": name, "state": result["state"], "version": result["version"], "checked_at": result["retrieved_at"]})
        return rows

    def link(self) -> dict:
        result = self.overview("pfsense")
        gateways = result["data"]["gateways"] if result["state"] == "connected" else []
        statuses = {g["status"] for g in gateways}
        overall = ("unknown" if not gateways else "down" if "down" in statuses else
                   "degraded" if "degraded" in statuses or "unknown" in statuses else "ok")
        return {"state": result["state"], "overall": overall, "gateways": gateways, "retrieved_at": result["retrieved_at"]}
