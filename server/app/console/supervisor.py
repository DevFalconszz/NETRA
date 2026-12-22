"""Inicia, para e observa o processo do Core, sem expor nada além do que o Core já expõe."""

import os
import socket
import subprocess
import sys
import time

from app.integrations.errors import IntegrationError
from app.integrations.http import ReadOnlyClient, probe_fingerprint
from app.paths import Layout, frozen

LOG_LIMIT = 5 * 1024 * 1024
def _core_port() -> int:
    """Porta do Core: 8443 por padrão; ``NETRA_CORE_PORT`` (1024-65535) resolve conflitos de porta."""
    try:
        value = int(os.environ.get("NETRA_CORE_PORT", "8443"))
    except ValueError:
        return 8443
    return value if 1024 <= value <= 65535 else 8443


CORE_PORT = _core_port()


def self_command() -> list[str]:
    """Como reexecutar este mesmo programa (executável empacotado ou ``python -m``)."""
    return [sys.executable] if frozen() else [sys.executable, "-m", "app.launcher"]


def lan_addresses() -> list[str]:
    """Endereços IPv4 privados deste computador (sem enviar tráfego para a internet)."""
    found: list[str] = []
    candidates = []
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.connect(("10.255.255.255", 1))   # UDP não envia pacote: só escolhe a interface de saída
        candidates.append(probe.getsockname()[0])
        probe.close()
    except OSError:
        pass
    try:
        candidates += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        pass
    for address in candidates:
        parts = address.split(".")
        private = address.startswith(("10.", "192.168.")) or (len(parts) == 4 and parts[0] == "172" and 16 <= int(parts[1]) <= 31)
        if private and address not in found:
            found.append(address)
    return found


def port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(("127.0.0.1", port)) == 0


class CoreSupervisor:
    def __init__(self, layout: Layout, port: int = CORE_PORT, command: list[str] | None = None):
        self.layout, self.port = layout, port
        self._command = command or self_command()
        self._process: subprocess.Popen | None = None
        self.log_path = layout.logs / "core.log"

    @property
    def running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    @property
    def pid(self) -> int | None:
        return self._process.pid if self.running else None

    def start(self) -> None:
        if self.running:
            return
        if port_in_use(self.port):
            raise RuntimeError(f"A porta {self.port} já está em uso por outro programa.")
        self.layout.logs.mkdir(parents=True, exist_ok=True)
        if self.log_path.exists() and self.log_path.stat().st_size > LOG_LIMIT:
            self.log_path.replace(self.log_path.with_suffix(".log.1"))
        log = open(self.log_path, "ab")
        flags = 0x08000000 if os.name == "nt" else 0    # CREATE_NO_WINDOW
        try:
            self._process = subprocess.Popen(
                [*self._command, "core", "--port", str(self.port), "--host", "0.0.0.0"],
                stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, creationflags=flags,
                env={**os.environ, "NETRA_HOME": str(self.layout.home), "NETRA_DATABASE_URL": self.layout.database_url,
                     "NETRA_INTEGRATIONS_DIR": str(self.layout.integrations),
                     "NETRA_MODE_FILE": str(self.layout.mode_file)})
        finally:
            log.close()

    def stop(self, timeout: float = 6.0) -> None:
        process = self._process
        if process is None or process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(3)

    def healthy(self, timeout: float = 1.5) -> bool:
        """Pergunta ao próprio Core (pela identidade fixada dele) se está respondendo."""
        if not self.running:
            return False
        url = f"https://127.0.0.1:{self.port}/api/v1"
        try:
            pin = probe_fingerprint(url, timeout)
            return ReadOnlyClient(url, header=("X-Netra-Console", "1"), pin=pin, timeout=timeout).get_json("/health").get("status") == "ok"
        except (IntegrationError, ValueError, AttributeError):
            return False

    def wait_healthy(self, seconds: float = 20.0) -> bool:
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if self.healthy():
                return True
            if not self.running:
                return False
            time.sleep(0.4)
        return False

    def tail(self, lines: int = 200) -> list[str]:
        if not self.log_path.exists():
            return []
        with open(self.log_path, "rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            handle.seek(max(0, size - 64 * 1024))
            data = handle.read().decode("utf-8", errors="replace")
        return data.splitlines()[-lines:]
