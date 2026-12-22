"""Fala com a Central de Comando local (a mesma lógica do painel web): descobre, inicia em segundo plano se preciso e chama a API.

A Central só escuta em 127.0.0.1 e exige o token que ela grava em ``central.json`` (legível só pelo usuário do sistema).
"""

import http.cookiejar
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable

from app.paths import Layout, frozen


class CliError(Exception):
    """Falha esperada, com mensagem para o operador (nunca inclui credenciais)."""


Transport = Callable[[str, str, dict | None], tuple[int, dict]]


class CentralClient:
    def __init__(self, layout: Layout, transport: Transport | None = None, spawn: bool = True, wait: float = 25.0):
        self.layout, self._transport, self._spawn, self._wait = layout, transport, spawn, wait
        self._opener = None
        self._port: int | None = None

    # ---- descoberta ----
    def _info(self) -> dict | None:
        try:
            info = json.loads((self.layout.home / "central.json").read_text())
            return info if isinstance(info.get("port"), int) and isinstance(info.get("token"), str) else None
        except (OSError, ValueError):
            return None

    def _alive(self, info: dict | None) -> bool:
        if not info:
            return False
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{info['port']}/api/ping", timeout=1.5) as reply:
                return json.load(reply).get("app") == "netra-central"
        except (OSError, ValueError):
            return False

    def _start_central(self) -> None:
        command = [sys.executable, "central", "--no-browser"] if frozen() else [sys.executable, "-m", "app.launcher", "central", "--no-browser"]
        flags = (0x00000008 | 0x00000200) if os.name == "nt" else 0
        subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=flags, start_new_session=(os.name != "nt"), close_fds=True)

    def ensure(self) -> dict:
        info = self._info()
        if self._alive(info):
            return info
        if not self._spawn:
            raise CliError("A Central não está em execução.")
        self._start_central()
        deadline = time.monotonic() + self._wait
        while time.monotonic() < deadline:
            time.sleep(0.4)
            info = self._info()
            if self._alive(info):
                return info
        raise CliError("Não foi possível iniciar a Central de Comando. Veja o log em " + str(self.layout.logs))

    def ensure_running(self) -> None:
        """Garante a Central só se já houver uma (não inicia uma Central apenas para encerrá-la)."""
        if self._transport is None and not self._alive(self._info()):
            raise CliError("A Central não está em execução.")

    def panel_url(self) -> str:
        info = self.ensure()
        return f"http://127.0.0.1:{info['port']}/?t={info['token']}"

    # ---- chamadas ----
    def _real(self, method: str, path: str, body: dict | None) -> tuple[int, dict]:
        if self._opener is None:
            info = self.ensure()
            self._port = info["port"]
            self._opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            self._opener.open(f"http://127.0.0.1:{self._port}/?t={info['token']}", timeout=10).read()
        request = urllib.request.Request(f"http://127.0.0.1:{self._port}{path}", method=method,
                                         data=json.dumps(body).encode() if body is not None else None,
                                         headers={"X-Netra-Console": "1", "Content-Type": "application/json"})
        try:
            with self._opener.open(request, timeout=120) as reply:
                return reply.status, json.load(reply)
        except urllib.error.HTTPError as error:
            try:
                return error.code, json.loads(error.read() or b"{}")
            except ValueError:
                return error.code, {}
        except (OSError, ValueError):
            raise CliError("Sem resposta da Central. Ela ainda está em execução?") from None

    def call(self, method: str, path: str, body: dict | None = None) -> dict:
        status, data = (self._transport or self._real)(method, path, body)
        if status >= 400:
            raise CliError(str(data.get("error") or f"Falha ({status})."))
        return data
