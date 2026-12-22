#!/usr/bin/env python3
"""Executa cliente JVM vs Core TLS local usando somente credenciais sintéticas."""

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
USER = "operador.sintetico"
PASSWORD = "senha-sintetica-integracao-123"


def run(command, **kwargs):
    subprocess.run(command, check=True, **kwargs)


def main() -> int:
    java_home = os.environ.get("JAVA_HOME")
    if not java_home:
        print("Defina JAVA_HOME com um JDK completo e ANDROID_HOME com o SDK Android.", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="netra-mobile-integration-") as directory:
        temporary = Path(directory)
        certificate, key, store = temporary / "cert.pem", temporary / "key.pem", temporary / "trust.p12"
        env = os.environ.copy()
        env.update({"NETRA_ENV": "development", "NETRA_DATABASE_URL": f"sqlite:///{temporary / 'netra.db'}",
                    "NETRA_API_PREFIX": "/api/v1", "NETRA_LOG_LEVEL": "WARNING",
                    # Nunca tocar no cofre de integrações do operador: usa um diretório vazio e descartável.
                    "NETRA_INTEGRATIONS_DIR": str(temporary / "integrations"),
                    "NETRA_MODE_FILE": str(temporary / "mode.json")})
        # Certificado gerado pela mesma ferramenta que o operador usa (ADR 0009).
        tls_dir = temporary / "tls"
        printed = subprocess.run([sys.executable, "-m", "app.tls_setup", "--dir", str(tls_dir), "--name", "localhost"],
                                 cwd=SERVER, env=env, check=True, capture_output=True, text=True).stdout.splitlines()
        pin = next(line for line in printed if line.count(":") == 31)
        certificate, key = tls_dir / "netra-core.crt", tls_dir / "netra-core.key"
        run([str(Path(java_home) / "bin/keytool"), "-importcert", "-noprompt", "-alias", "netra-synthetic",
             "-file", str(certificate), "-keystore", str(store), "-storetype", "PKCS12", "-storepass", "changeit"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=SERVER, env=env, stdout=subprocess.DEVNULL)
        setup = ("from app.db import engine; from app.setup_admin import provision_first_admin; "
                 "from app.demo_dataset import import_demo_dataset; "
                 f"provision_first_admin(engine, {USER!r}, {PASSWORD!r}); import_demo_dataset(engine)")
        run([sys.executable, "-c", setup], cwd=SERVER, env=env, stdout=subprocess.DEVNULL)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        process = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                                    "--port", str(port), "--ssl-keyfile", str(key), "--ssl-certfile", str(certificate),
                                    "--no-access-log"], cwd=SERVER, env=env,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            url = f"https://localhost:{port}/api/v1"
            context = ssl.create_default_context(cafile=str(certificate))
            deadline = time.monotonic() + 20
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
            env.update({"NETRA_TEST_CORE_URL": url, "NETRA_TEST_CORE_USER": USER,
                        "NETRA_TEST_CORE_PASSWORD": PASSWORD, "NETRA_TEST_CORE_PIN": pin,
                        "JAVA_TOOL_OPTIONS": f"-Djavax.net.ssl.trustStore={store} -Djavax.net.ssl.trustStorePassword=changeit"})
            run([str(MOBILE / "gradlew"), "--offline", "--no-daemon", ":app:testDebugUnitTest",
                 "--tests", "dev.netra.mobile.CoreIntegrationTest", "--tests", "dev.netra.mobile.CorePinIntegrationTest",
                 "--rerun-tasks"], cwd=MOBILE, env=env)
            for name in ("CoreIntegrationTest", "CorePinIntegrationTest"):
                report = MOBILE / f"app/build/test-results/testDebugUnitTest/TEST-dev.netra.mobile.{name}.xml"
                result = ET.parse(report).getroot()
                if result.get("tests") != "1" or result.get("skipped") != "0" or result.get("failures") != "0" or result.get("errors") != "0":
                    raise RuntimeError(f"Teste de integração {name} não executou com sucesso.")
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
    print("Cliente Kotlin e Core local TLS: fluxo sintético e identidade por impressão digital validados (JVM, não dispositivo Android).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
