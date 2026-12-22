"""Cobertura complementar do terminal: cliente HTTP real, teclas num pty, comandos e submenus."""

import http.server
import io
import json
import os
import sys
import threading

import pytest

from app.paths import Layout
from app.tui import ansi, commands
from app.tui.ansi import Ui
from app.tui.client import CentralClient, CliError
from app.tui.menu import Menu
from tests.test_tui import keys_from, run_menu, term  # noqa: F401  (fixture reutilizada)

TOKEN = "token-sintetico"


class FakeCentral(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _json(self, status, body, cookie=False):
        raw = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        if cookie:
            self.send_header("Set-Cookie", "netra_console=ok; Path=/")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path == "/api/ping":
            return self._json(200, {"app": "netra-central"})
        if self.path.startswith("/?t="):
            return self._json(200 if self.path.endswith(TOKEN) else 401, {}, cookie=True)
        if self.path == "/api/state":
            return self._json(200, {"ok": 1}) if "netra_console=ok" in self.headers.get("Cookie", "") else self._json(401, {"error": "sem cookie"})
        if self.path == "/api/falha":
            return self._json(500, {"error": "falhou"})
        self._json(404, {})

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", "0")))
        self._json(200, {"echo": self.headers.get("X-Netra-Console")})


@pytest.fixture()
def central(tmp_path):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeCentral)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    layout = Layout(tmp_path / "home")
    layout.ensure()
    (layout.home / "central.json").write_text(json.dumps({"port": server.server_address[1], "token": TOKEN}))
    yield layout, server
    server.shutdown()
    server.server_close()


def test_real_client_discovers_central_authenticates_and_reports_http_errors(central):
    layout, server = central
    client = CentralClient(layout, spawn=False)
    assert client.call("GET", "/api/state") == {"ok": 1}                 # troca o token por cookie e envia o cabeçalho da Central
    assert client.call("POST", "/api/x", {"a": 1}) == {"echo": "1"}
    with pytest.raises(CliError, match="falhou"):
        client.call("GET", "/api/falha")
    assert client.panel_url() == f"http://127.0.0.1:{server.server_address[1]}/?t={TOKEN}"
    client.ensure_running()


def test_client_starts_central_when_down_and_gives_up_with_a_clear_message(tmp_path, monkeypatch):
    layout = Layout(tmp_path / "home")
    layout.ensure()
    started = []
    client = CentralClient(layout, wait=0.6)
    monkeypatch.setattr(client, "_start_central", lambda: started.append(1))
    with pytest.raises(CliError, match="iniciar a Central"):
        client.ensure()
    assert started == [1]
    with pytest.raises(CliError, match="não está em execução"):
        client.ensure_running()
    (layout.home / "central.json").write_text("isto nao e json")
    assert client._info() is None


def test_read_key_without_terminal_reads_lines(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("S\n\nabc\n"))
    assert [ansi.read_key() for _ in range(4)] == ["s", "enter", "a", "esc"]


def test_read_key_in_a_real_pty_handles_arrows_letters_and_enter():
    pty = pytest.importorskip("pty")
    import tty

    master, slave = pty.openpty()
    tty.setcbreak(slave)                      # entrada disponível na hora: evita corrida entre escrever e ler
    saved = sys.stdin
    try:
        sys.stdin = os.fdopen(slave, "r", closefd=False)
        for raw, expected in ((b"\x1b[A", "up"), (b"\x1b[B", "down"), (b"\x1b[C", "right"), (b"\x1b[D", "left"), (b"Q", "q"), (b"\r", "enter"),
                              (b"\x7f", "backspace"), (b"\x1b", "esc")):
            os.write(master, raw)
            assert ansi.read_key() == expected
        with pytest.raises(KeyboardInterrupt):
            ansi._plain("\x03")                       # no Windows Ctrl-C chega como caractere; no Linux o terminal envia SIGINT
    finally:
        sys.stdin = saved
        os.close(master)
        os.close(slave)


def test_ui_helpers_rule_dot_and_clear():
    ui = Ui(color=True, unicode=True, width=60)
    assert "●" in ui.dot("ok") and "\x1b[" in ui.dot("bad") and ui.rule("Título").count("─") > 10
    plain = Ui(width=50)
    assert plain.dot("warn") == "*" and plain.rule().startswith("--")
    buffer = io.StringIO()
    ansi.clear(buffer)
    assert "\x1b[2J" in buffer.getvalue()


def test_setup_core_lifecycle_modes_and_backup_through_commands(term, monkeypatch):  # noqa: F811
    cli, layout, supervisor, client, http = term
    monkeypatch.setenv("SENHA_TESTE", "senha-sintetica-de-teste-1")
    code, out, err = cli("--sem-cor", "configurar", "--usuario", "administrador", "--senha-env", "SENHA_TESTE")
    assert code == 0 and "NETRA configurado" in out, err
    assert cli("configurar", "--usuario", "x", "--senha-env", "SENHA_TESTE")[0] == 1                  # já configurado
    assert cli("--sem-cor", "core", "iniciar")[0] == 0 and supervisor.started == 1
    assert "em execução" in cli("--sem-cor", "core", "status")[1]
    assert cli("core", "reiniciar")[0] == 0 and supervisor.started == 2
    assert cli("core", "parar")[0] == 0 and not supervisor.running
    code, out, _ = cli("--sem-cor", "backup", "criar", "--senha-env", "SENHA_TESTE")
    assert code == 0 and "Backup criado" in out and ".nbk" in out
    assert ".nbk" in cli("--sem-cor", "backup", "listar")[1]
    assert cli("--sem-cor", "atualizar", "auto-desligar")[0] == 0 and "desligada" in cli("--sem-cor", "atualizar", "auto-desligar")[1]
    assert "ligada" in cli("--sem-cor", "atualizar", "auto-ligar")[1]
    monkeypatch.delenv("SENHA_TESTE")
    assert cli("backup", "criar", "--senha-env", "SENHA_TESTE")[0] == 1                               # segredo vazio é recusado


def test_text_renderers_cover_every_shape():
    ui = Ui()
    assert commands._seconds(None) == "—" and commands._seconds(90061) == "1d 1h" and commands._seconds(3700) == "1h 1min"
    assert commands.text_integracao(ui, {"removed": True}) == ["Credencial removida."]
    assert commands.text_integracao(ui, {"removed": False})[0] == "Nada foi removido."
    rows = commands.text_integracao(ui, {"pfsense": {"ok": True, "version": "2"}, "unifi": {"ok": False, "error": "falhou"}})
    assert "ok · 2" in rows[0] and "falhou" in rows[1]
    assert commands.text_integracao(ui, {"endpoints": [{"path": "/x", "result": "ok"}], "note": "n"})[0] == "/x: ok"
    assert commands.text_integracao(ui, {"version": "1", "notes": ["a"]})[0].endswith("versão 1")
    assert commands.text_integracao(ui, {"x": 1}) == ["Concluído."]
    assert commands.text_atualizar(ui, {"cancelled": True}) == ["Cancelado."]
    assert commands.text_atualizar(ui, {"phase": "error", "message": "ruim"}) == ["ruim"]
    assert any("disponível: 9" in r for r in commands.text_atualizar(ui, {"current": "1", "available": True, "latest": {"version": "9"}}))
    assert commands.text_core(ui, {"running": True, "healthy": True, "port": 1})[0].endswith("(porta 1)")
    assert commands.text_historico(ui, {"data": []}) == ["Nenhuma ação executada."]
    assert "x" in commands.text_historico(ui, {"data": [{"created_at": None, "status": "ok", "title": "x", "target_label": "y"}]})[0]
    assert commands.text_logs(ui, {"lines": []}) == ["(sem registros)"] and commands.text_encerrar(ui, {})[0] == "Nada a encerrar."
    assert commands.text_painel(ui, {"url": "u"})[0].endswith("u")
    mode = {"mode": "interactive", "enabled": ["a"], "credentials": {"pfsense": True}, "actions": [{"id": "a", "tier": "T1", "title": "t", "enabled": True, "unvalidated": True}]}
    assert any("não validada" in r for r in commands.text_modo(ui, mode)) and any("pfsense=sim" in r for r in commands.text_modo(ui, mode))
    net = {"link": {"state": "down", "overall": "down", "gateways": []}, "pfsense": {"state": "unreachable", "version": None, "data": None},
           "unifi": {"state": "unreachable", "version": None, "data": None}}
    assert "pfSense não conectado." in commands.text_rede(ui, net)


def test_integration_prompts_and_removal_in_commands(term, monkeypatch):  # noqa: F811
    cli, layout, *_ = term
    monkeypatch.setattr("builtins.input", lambda prompt="": "n")
    code, out, _ = cli("--sem-cor", "integracao", "remover", "unifi")
    assert code == 0 and "Nada foi removido" in out
    monkeypatch.setattr("builtins.input", lambda prompt="": "nao")
    assert cli("integracao", "conectar", "unifi", "--url", "https://127.0.0.1:1")[0] == 1               # sem equipamento: erro claro
    monkeypatch.setattr("builtins.input", lambda prompt="": "s")
    assert cli("integracao", "remover", "unifi")[0] == 0
    assert cli("integracao", "chave-acao", "unifi", "--segredo-env", "NAO_EXISTE")[0] == 1


def test_menu_submenus_and_prompts(term):  # noqa: F811
    cli, layout, supervisor, client, http = term
    answers = iter(["https://127.0.0.1:1", "", "", "", ""])
    out = io.StringIO()
    Menu(client, Ui(width=80), out, keys=keys_from("i", "l", "x", "t", "x", "o", "x", "f", "x", "0", "a", "v", "x", "i", "x", "d", "x", "0",
                                                   "b", "l", "x", "0", "l", "x", "p", "x", "q"), ask=lambda prompt="": next(answers, "")).run()
    screen = out.getvalue()
    for expected in ("Integrações", "Atualizações", "Backup", "Logs", "linha 1", "Erro"):
        assert expected in screen
    screen = run_menu(client, "m", "v", "x", "h", "x", "0", "q")
    assert "Modo atual" in screen and "Nenhuma ação executada" in screen
    screen = run_menu(client, "up", "esc")                                   # seta para cima dá a volta até "Sair"
    assert "> [Q] Sair" in screen
