"""Leitura de integrações com cache curto, estados explícitos e isolamento de falhas.

Uma integração fora do ar ou com credencial recusada nunca derruba as demais. Falhas ficam em cache negativo (mais
longo para credencial recusada ou identidade alterada) para não martelar o equipamento nem bloquear a conta.
"""

import threading
import time
from collections import defaultdict
from collections.abc import Callable
from datetime import datetime, timezone

from app.integrations import registry
from app.integrations.errors import IntegrationError
from app.integrations.vault import CredentialVault, Entry, VaultError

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

    def _client(self, entry: Entry):
        return registry.require(entry.kind).make_client(entry, self._timeout)

    def _result(self, name: str, state: str, version: str | None = None, data: dict | list | None = None) -> dict:
        return {"name": name, "state": state, "version": version, "retrieved_at": _now(), "data": data}

    def _run(self, name: str, key: str, produce: Callable[[Entry, object], tuple[str | None, dict | list]]) -> dict:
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
    @staticmethod
    def _read(entry: Entry, client, method: str = "overview"):
        spec = registry.require(entry.kind)
        adapter = spec.make_adapter(client, entry)
        version = adapter.detect()
        return version, getattr(adapter, method)()

    def overview(self, name: str) -> dict:
        if registry.get(name) is None:
            raise KeyError(name)
        return self._run(name, f"overview:{name}", lambda entry, client: self._read(entry, client))

    def clients(self, name: str = "unifi") -> dict:
        spec = registry.get(name)
        if spec is None or not spec.clients:
            raise KeyError(name)
        return self._run(name, f"clients:{name}", lambda entry, client: self._read(entry, client, "clients"))

    def states(self, core_api_only: bool = False) -> list[dict]:
        rows = []
        for name in registry.kinds(core_api_only):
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
