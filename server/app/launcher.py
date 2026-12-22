"""Ponto de entrada único do NETRA: Central de Comando (padrão), Core, CLIs e autoteste.

    netra-central                 abre a Central de Comando (navegador local)
    netra-central core            executa o Core em HTTPS (usado pela Central)
    netra-central integrations …  configura pfSense/UniFi no terminal
    netra-central backup …        backup e restauração
    netra-central self-test       verifica a instalação de ponta a ponta (usado no CI)
"""

import argparse
import json
import secrets
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

from app.paths import Layout, apply_environment, data_home
from app.version import VERSION


def _quiet_streams(layout: Layout) -> None:
    """Executável sem console (Windows): redireciona stdout/stderr para um arquivo, nunca falha ao imprimir."""
    if sys.stdout is None or sys.stderr is None:
        layout.ensure()
        handle = open(layout.logs / "central.log", "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stdout or handle
        sys.stderr = sys.stderr or handle


def run_core(layout: Layout, host: str, port: int) -> int:
    from app.main import app
    from app.migrate import upgrade_with_backup
    from app.serve import build_config

    # Instalação atualizada por cima: aplica migrações novas (com cópia de segurança do banco) antes de atender.
    saved = upgrade_with_backup(layout.database_url, layout.database, layout.backups)
    if saved is not None:
        print(f"Banco atualizado; cópia anterior em {saved}", flush=True)
    config = build_config(layout.tls, host, port)
    import uvicorn

    uvicorn.run(app, host=config["host"], port=config["port"], ssl_keyfile=config["ssl_keyfile"],
                ssl_certfile=config["ssl_certfile"], access_log=False, log_config=None)
    return 0


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def _existing_instance(layout: Layout) -> str | None:
    """Se já houver uma Central aberta, devolve o link dela (abrir de novo só reabre o navegador)."""
    path = layout.home / "central.json"
    try:
        info = json.loads(path.read_text())
        with urllib.request.urlopen(f"http://127.0.0.1:{int(info['port'])}/api/ping", timeout=1.5) as reply:
            if json.load(reply).get("app") == "netra-central":
                return f"http://127.0.0.1:{int(info['port'])}/?t={info['token']}"
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def run_central(layout: Layout, open_browser: bool = True, port: int = 0, autostart: bool = True) -> int:
    existing = _existing_instance(layout)
    if existing:
        print("A Central já está aberta:", existing)
        if open_browser:
            webbrowser.open(existing)
        return 0
    import uvicorn

    from app.console.server import create_console_app
    from app.console.supervisor import CoreSupervisor
    from app.db import engine

    token = secrets.token_urlsafe(24)
    port = port or _free_port()
    supervisor = CoreSupervisor(layout)
    app = create_console_app(layout, token, supervisor, engine)
    app.state.port = port
    url = f"http://127.0.0.1:{port}/?t={token}"
    info = layout.home / "central.json"
    info.write_text(json.dumps({"port": port, "token": token}))
    info.chmod(0o600)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None, access_log=False))

    def after_start() -> None:
        while not server.started:
            time.sleep(0.1)
        if autostart and (layout.tls / "netra-core.crt").exists():
            try:
                supervisor.start()
            except RuntimeError as error:
                print("Core não iniciado:", error)
        print(f"NETRA Central {VERSION} em {url}")
        if open_browser:
            webbrowser.open(url)

    threading.Thread(target=after_start, daemon=True).start()
    try:
        server.run()
    finally:
        supervisor.stop()
        info.unlink(missing_ok=True)
    return 0


def self_test(layout: Layout) -> int:
    """Instala em pasta temporária, sobe o Core e a Central e confere as respostas (valida o executável)."""
    import tempfile

    import uvicorn
    from sqlalchemy import create_engine

    from app.console.server import create_console_app
    from app.console.supervisor import CoreSupervisor
    from app.integrations.http import ReadOnlyClient, probe_fingerprint

    with tempfile.TemporaryDirectory(prefix="netra-selftest-", ignore_cleanup_errors=True) as tmp:
        temp = Layout(Path(tmp) / "home")
        temp.ensure()
        engine = create_engine(temp.database_url)
        token = secrets.token_urlsafe(16)
        port = _free_port()
        core_port = _free_port()
        supervisor = CoreSupervisor(temp, port=core_port)
        app = create_console_app(temp, token, supervisor, engine)
        app.state.port = port
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None, access_log=False))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.1)
            base = f"http://127.0.0.1:{port}"
            headers = {"X-Netra-Console": "1", "Cookie": f"netra_console={token}", "Content-Type": "application/json"}

            def call(method: str, path: str, body: dict | None = None) -> dict:
                request = urllib.request.Request(base + path, method=method, headers=headers,
                                                 data=json.dumps(body).encode() if body is not None else None)
                try:
                    with urllib.request.urlopen(request, timeout=60) as reply:
                        return json.load(reply)
                except urllib.error.HTTPError as error:
                    raise AssertionError(f"{method} {path} → HTTP {error.code}: {error.read().decode(errors='replace')[:300]}") from None

            state = call("GET", "/api/state")
            assert state["setup"]["initialized"] is False, "instalação nova deveria estar não configurada"
            setup = call("POST", "/api/setup", {"username": "selftest.admin", "password": "senha-de-autoteste-123"})
            assert len(setup["fingerprint"]) == 95, "impressão digital inválida"
            started = call("POST", "/api/core/start")
            assert started["running"] and started["healthy"], "Core não ficou saudável"
            url = f"https://127.0.0.1:{core_port}/api/v1"
            pin = probe_fingerprint(url, 5)
            assert pin == setup["fingerprint"], "identidade do Core difere da exibida pela Central"
            assert ReadOnlyClient(url, header=("X-Test", "1"), pin=pin, timeout=5).get_json("/health/ready").get("status") == "ready"
            call("POST", "/api/core/stop")
            assert call("GET", "/api/state")["core"]["running"] is False
        finally:
            supervisor.stop()
            server.should_exit = True
            thread.join(10)
            engine.dispose()   # Windows não apaga arquivos que o SQLite ainda mantém abertos
    print(f"AUTOTESTE OK · NETRA {VERSION}")
    return 0


def main(argv: list[str] | None = None) -> int:
    layout = Layout(data_home())
    apply_environment(layout)
    _quiet_streams(layout)
    args = list(sys.argv[1:] if argv is None else argv)
    if args[:1] == ["integrations"]:
        from app.integrations.cli import main as integrations

        return integrations(args[1:])
    if args[:1] == ["backup"]:
        from app.backup import main as backup

        return backup(args[1:])
    parser = argparse.ArgumentParser(prog="netra-central", description="NETRA Central de Comando.")
    parser.add_argument("--version", action="version", version=f"NETRA {VERSION}")
    sub = parser.add_subparsers(dest="command")
    core = sub.add_parser("core", help="Executa o Core em HTTPS.")
    core.add_argument("--host", default="0.0.0.0")
    core.add_argument("--port", type=int, default=8443)
    central = sub.add_parser("central", help="Abre a Central de Comando (padrão).")
    central.add_argument("--no-browser", action="store_true")
    central.add_argument("--port", type=int, default=0)
    central.add_argument("--no-autostart", action="store_true")
    sub.add_parser("self-test", help="Verifica a instalação.")
    sub.add_parser("paths", help="Mostra onde ficam os dados.")
    parsed = parser.parse_args(args)
    if parsed.command == "core":
        return run_core(layout, parsed.host, parsed.port)
    if parsed.command == "self-test":
        return self_test(layout)
    if parsed.command == "paths":
        print(json.dumps({"home": str(layout.home), "database": str(layout.database), "tls": str(layout.tls),
                          "integrations": str(layout.integrations), "backups": str(layout.backups), "logs": str(layout.logs)}, indent=2))
        return 0
    return run_central(layout, open_browser=not getattr(parsed, "no_browser", False), port=getattr(parsed, "port", 0),
                       autostart=not getattr(parsed, "no_autostart", False))


def entry() -> int:
    """Como ``main``, mas nunca deixa uma exceção virar caixa de diálogo (Windows sem console): grava o erro em arquivo."""
    try:
        return main()
    except SystemExit as stop:
        return stop.code if isinstance(stop.code, int) else (0 if stop.code is None else 1)
    except BaseException:   # noqa: BLE001
        import traceback

        try:
            layout = Layout(data_home())
            layout.ensure()
            with open(layout.logs / "central-error.log", "a", encoding="utf-8") as handle:
                handle.write(traceback.format_exc() + "\n")
        except OSError:
            pass
        return 1


if __name__ == "__main__":
    raise SystemExit(entry())
