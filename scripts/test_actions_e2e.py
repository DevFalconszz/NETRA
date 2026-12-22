#!/usr/bin/env python3
"""Ponta a ponta das ações: cliente Kotlin (JVM) → Core real em TLS → pfSense e UniFi **falsos** (dados sintéticos).

Prova, sem equipamento real: modo de interação lido do arquivo, cofre com chaves de leitura e de ação, senha errada negada
sem escrever nada, confirmação digitada nas ações T2, execução, verificação em segundo plano e o que de fato chegou aos
equipamentos. Requer JAVA_HOME, ANDROID_HOME e as dependências do Core (``make install``).
"""

import os
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "server"
MOBILE = ROOT / "apps/mobile"
sys.path.insert(0, str(SERVER))
USER, PASSWORD = "operador.sintetico", "senha-sintetica-integracao-123"


def main() -> int:
    java_home = os.environ.get("JAVA_HOME")
    if not java_home:
        print("Defina JAVA_HOME com um JDK completo e ANDROID_HOME com o SDK Android.", file=sys.stderr)
        return 2
    from tests.fake_equipment import KEY, FakeEquipment, PfLab, UnifiLab  # noqa: E402

    from app.actions.mode import ModeStore  # noqa: E402
    from app.integrations.vault import CredentialVault, Entry  # noqa: E402

    unifi_lab, pf_lab = UnifiLab(), PfLab()
    with tempfile.TemporaryDirectory(prefix="netra-actions-e2e-") as directory, \
            FakeEquipment(Path(directory) / "u", unifi_lab.routes(), post_routes=unifi_lab.post_routes()) as unifi, \
            FakeEquipment(Path(directory) / "p", pf_lab.routes(), header="X-API-Key", post_routes=pf_lab.post_routes()) as pf:
        temporary = Path(directory)
        vault = CredentialVault(temporary / "integrations")
        for name, equipment, kind in (("unifi", unifi, "unifi"), ("pfsense", pf, "pfsense")):
            vault.put(name, Entry(kind, equipment.url, equipment.fingerprint, KEY))
            vault.put(f"{name}-actions", Entry(kind, equipment.url, equipment.fingerprint, KEY))
        ModeStore(temporary / "mode.json").write("interactive", ["pfsense.wol.send", "pfsense.service.restart", "unifi.device.restart"])
        env = os.environ.copy()
        env.update({"NETRA_ENV": "development", "NETRA_DATABASE_URL": f"sqlite:///{temporary / 'netra.db'}", "NETRA_API_PREFIX": "/api/v1",
                    "NETRA_LOG_LEVEL": "WARNING", "NETRA_INTEGRATIONS_DIR": str(temporary / "integrations"),
                    "NETRA_MODE_FILE": str(temporary / "mode.json"), "NETRA_INTEGRATIONS_CACHE_SECONDS": "0"})
        env.pop("NETRA_FORCE_READ_ONLY", None)
        tls_dir = temporary / "tls"
        printed = subprocess.run([sys.executable, "-m", "app.tls_setup", "--dir", str(tls_dir), "--name", "localhost"], cwd=SERVER, env=env,
                                 check=True, capture_output=True, text=True).stdout.splitlines()
        assert any(line.count(":") == 31 for line in printed), "impressão digital do Core não exibida"
        certificate, key = tls_dir / "netra-core.crt", tls_dir / "netra-core.key"
        store = temporary / "trust.p12"
        subprocess.run([str(Path(java_home) / "bin/keytool"), "-importcert", "-noprompt", "-alias", "netra-synthetic", "-file", str(certificate),
                        "-keystore", str(store), "-storetype", "PKCS12", "-storepass", "changeit"], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=SERVER, env=env, check=True, stdout=subprocess.DEVNULL)
        setup = ("from app.db import engine; from app.setup_admin import provision_first_admin; "
                 f"provision_first_admin(engine, {USER!r}, {PASSWORD!r})")
        subprocess.run([sys.executable, "-c", setup], cwd=SERVER, env=env, check=True, stdout=subprocess.DEVNULL)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        process = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port),
                                    "--ssl-keyfile", str(key), "--ssl-certfile", str(certificate), "--no-access-log"],
                                   cwd=SERVER, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            url = f"https://localhost:{port}/api/v1"
            context = ssl.create_default_context(cafile=str(certificate))
            deadline = time.monotonic() + 25
            while True:
                if process.poll() is not None:
                    raise RuntimeError("Core de teste encerrou antes de ficar pronto.")
                try:
                    with urllib.request.urlopen(url + "/health/ready", context=context, timeout=1) as response:
                        if response.status == 200:
                            break
                except (OSError, urllib.error.URLError):
                    if time.monotonic() >= deadline:
                        raise RuntimeError("Core de teste não ficou pronto.") from None
                    time.sleep(0.1)
            env.update({"NETRA_TEST_CORE_URL": url, "NETRA_TEST_CORE_USER": USER, "NETRA_TEST_CORE_PASSWORD": PASSWORD,
                        "NETRA_TEST_ACTIONS_E2E": "1",
                        "JAVA_TOOL_OPTIONS": f"-Djavax.net.ssl.trustStore={store} -Djavax.net.ssl.trustStorePassword=changeit"})
            subprocess.run([str(MOBILE / "gradlew"), "--offline", "--no-daemon", ":app:testDebugUnitTest", "--tests",
                            "dev.netra.mobile.ActionsE2EIntegrationTest", "--rerun-tasks"], cwd=MOBILE, env=env, check=True)
            report = ET.parse(MOBILE / "app/build/test-results/testDebugUnitTest/TEST-dev.netra.mobile.ActionsE2EIntegrationTest.xml").getroot()
            if report.get("tests") != "1" or report.get("skipped") != "0" or report.get("failures") != "0" or report.get("errors") != "0":
                raise RuntimeError("O teste ponta a ponta das ações não executou com sucesso.")
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        # O que de fato chegou aos equipamentos: exatamente as três ações autorizadas, nada mais.
        expected_pf = [("/api/v2/services/wake_on_lan/send", {"interface": "lan", "mac_addr": "aa:bb:cc:dd:ee:01"}),
                       ("/api/v2/status/service", {"name": "unbound", "action": "restart"})]
        if pf.posts != expected_pf:
            raise RuntimeError(f"Escritas inesperadas no pfSense falso: {pf.posts}")
        if [body for _, body in unifi.posts] != [{"action": "RESTART"}]:
            raise RuntimeError(f"Escritas inesperadas no UniFi falso: {unifi.posts}")
    print("App (Kotlin) → Core real (TLS) → pfSense/UniFi falsos: modo, senha, confirmação T2, execução e verificação validados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
