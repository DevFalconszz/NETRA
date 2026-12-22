#!/usr/bin/env python3
"""Atualização ponta a ponta com o executável REAL e um "GitHub falso" local (só loopback).

    test_update_e2e.py linux TARBALL            instala com scripts/install.sh e atualiza para uma versão "nova"
    test_update_e2e.py windows SETUP.exe DIR     DIR já tem o programa instalado (instalador silencioso); atualiza e confere a reabertura
    test_update_e2e.py check EXECUTAVEL          só verifica: "versão nova disponível" e que nada é instalado

O pacote entregue pelo feed é o mesmo da build (a versão anunciada é maior), o que exercita download, conferência do
SHA-256, parada do Core, troca dos arquivos/instalador e reabertura, sem depender da internet.
"""

import hashlib
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAG = "v0.9.0-experimental"


def serve_feed(asset: Path, name: str):
    sums = f"{hashlib.sha256(asset.read_bytes()).hexdigest()}  {name}\n".encode()

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            base = f"http://127.0.0.1:{self.server.server_address[1]}"
            if self.path.split("?")[0] == "/releases":
                body = json.dumps([{"tag_name": TAG, "draft": False, "body": "versão de teste", "html_url": base + "/x", "assets": [
                    {"name": name, "state": "uploaded", "size": asset.stat().st_size, "browser_download_url": f"{base}/files/{name}"},
                    {"name": "SHA256SUMS-desktop.txt", "state": "uploaded", "size": len(sums), "browser_download_url": f"{base}/files/SHA256SUMS-desktop.txt"}]}]).encode()
            elif self.path == f"/files/{name}":
                body = asset.read_bytes()
            elif self.path == "/files/SHA256SUMS-desktop.txt":
                body = sums
            else:
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def output_of(result: subprocess.CompletedProcess, home: Path) -> str:
    text = (result.stdout or "") + (result.stderr or "")
    for log in (home / "logs").glob("*.log"):       # executável sem console (Windows) escreve aqui
        text += log.read_text(errors="replace")
    return text


def linux(tarball: Path) -> int:
    with tempfile.TemporaryDirectory(prefix="netra-update-e2e-") as directory:
        base = Path(directory)
        home, data = base / "home", base / "dados"
        sums = base / "SHA256SUMS-desktop.txt"
        sums.write_text(f"{hashlib.sha256(tarball.read_bytes()).hexdigest()}  netra-central-linux-x64.tar.gz\n")
        env = {**os.environ, "HOME": str(home), "XDG_DATA_HOME": str(home / ".local/share"), "NETRA_HOME": str(data)}
        subprocess.run(["sh", str(ROOT / "scripts/install.sh"), "--from-file", str(tarball), "--sums", str(sums), "--no-launch"],
                       env=env, check=True, capture_output=True)
        prefix = home / ".local/opt/netra-central"
        exe = prefix / "netra-central"
        marker = prefix / "marcador-da-versao-antiga.txt"
        marker.write_text("só existe na instalação anterior")
        server, api = serve_feed(tarball, "netra-central-linux-x64.tar.gz")
        env["NETRA_UPDATE_API"] = api
        try:
            check = subprocess.run([str(exe), "update", "--check"], env=env, capture_output=True, text=True, timeout=60)
            assert check.returncode == 0 and "Versão nova disponível: 0.9.0-experimental" in check.stdout, check.stdout + check.stderr
            assert marker.exists(), "--check não pode instalar nada"
            done = subprocess.run([str(exe), "update", "--yes"], env=env, capture_output=True, text=True, timeout=180)
            assert done.returncode == 0 and "Concluído" in done.stdout, done.stdout + done.stderr
            assert not marker.exists(), "os arquivos da versão antiga deveriam ter sido substituídos"
            assert not Path(str(prefix) + ".old").exists() and not Path(str(prefix) + ".new").exists()
            version = subprocess.run([str(exe), "--version"], env=env, capture_output=True, text=True, timeout=60)
            assert version.returncode == 0 and "NETRA" in version.stdout, version.stdout + version.stderr
            test = subprocess.run([str(exe), "self-test"], env=env, capture_output=True, text=True, timeout=180)
            assert test.returncode == 0 and "AUTOTESTE OK" in test.stdout, test.stdout + test.stderr
            print("Linux: atualização automática (download, SHA-256, troca de arquivos) validada com o executável real.")
        finally:
            server.shutdown()
    return 0


def windows(setup: Path, install_dir: Path) -> int:
    with tempfile.TemporaryDirectory(prefix="netra-update-e2e-") as directory:
        home = Path(directory) / "dados"
        env = {**os.environ, "NETRA_HOME": str(home)}
        server, api = serve_feed(setup, "NETRA-Central-Setup.exe")
        env["NETRA_UPDATE_API"] = api
        exe = install_dir / "netra-central.exe"
        try:
            check = subprocess.run([str(exe), "update", "--check"], env=env, capture_output=True, text=True, timeout=90)
            text = output_of(check, home)
            assert check.returncode == 0 and "Versão nova disponível: 0.9.0-experimental" in text, text
            done = subprocess.run([str(exe), "update", "--yes"], env=env, capture_output=True, text=True, timeout=240)
            text = output_of(done, home)
            assert done.returncode == 0 and "Concluído" in text, text
            # O instalador silencioso roda depois que este processo sai e reabre a Central (parâmetro /RELAUNCH=1).
            info = home / "central.json"
            deadline = time.monotonic() + 180
            while not info.exists():
                if time.monotonic() > deadline:
                    raise AssertionError("A Central não reabriu depois da atualização.\n" + output_of(done, home))
                time.sleep(2)
            port = json.loads(info.read_text())["port"]
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping", timeout=10) as reply:
                assert json.load(reply)["app"] == "netra-central"
            print("Windows: atualização silenciosa pelo instalador oficial e reabertura da Central validadas.")
        finally:
            server.shutdown()
            subprocess.run(["taskkill", "/F", "/IM", "netra-central.exe"], capture_output=True)
    return 0


def check_only(exe: Path) -> int:
    with tempfile.TemporaryDirectory(prefix="netra-update-e2e-") as directory:
        home = Path(directory) / "dados"
        asset = Path(directory) / "pacote.bin"
        asset.write_bytes(b"conteudo-sintetico")
        server, api = serve_feed(asset, "NETRA-Central-Setup.exe" if sys.platform == "win32" else "netra-central-linux-x64.tar.gz")
        try:
            result = subprocess.run([str(exe), "update", "--check"], env={**os.environ, "NETRA_HOME": str(home), "NETRA_UPDATE_API": api},
                                    capture_output=True, text=True, timeout=90)
            text = output_of(result, home)
            assert result.returncode == 0 and "Versão nova disponível" in text, text
            print("Verificação de atualização validada.")
        finally:
            server.shutdown()
    return 0


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "linux" and len(sys.argv) == 3:
        raise SystemExit(linux(Path(sys.argv[2])))
    if mode == "windows" and len(sys.argv) == 4:
        raise SystemExit(windows(Path(sys.argv[2]), Path(sys.argv[3])))
    if mode == "check" and len(sys.argv) == 3:
        raise SystemExit(check_only(Path(sys.argv[2])))
    print(__doc__, file=sys.stderr)
    raise SystemExit(2)
