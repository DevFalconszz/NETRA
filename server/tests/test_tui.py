"""NETRA no terminal: comandos categorizados, saída JSON, erros, menu por teclas e modo sem cor."""

import io
import json
import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app.console.server import create_console_app
from app.integrations.vault import CredentialVault
from app.paths import Layout
from app.tui import ansi
from app.tui.ansi import Ui
from app.tui.cli import run
from app.tui.client import CentralClient, CliError
from app.tui.menu import Menu
from tests.fake_equipment import KEY, FakeEquipment, pfsense_routes
from tests.test_console import PORT, TOKEN, FakeSupervisor

ESC = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


@pytest.fixture()
def term(tmp_path):
    layout = Layout(tmp_path / "home")
    layout.ensure()
    supervisor = FakeSupervisor()
    app = create_console_app(layout, TOKEN, supervisor, create_engine(layout.database_url))
    app.state.port = PORT
    http = TestClient(app, base_url=f"http://127.0.0.1:{PORT}")
    http.cookies.set("netra_console", TOKEN)
    http.headers.update({"X-Netra-Console": "1"})

    def transport(method, path, body):
        reply = http.request(method, path, json=body)
        return reply.status_code, reply.json()

    client = CentralClient(layout, transport=transport, spawn=False)

    def cli(*argv, **kwargs):
        out, err = io.StringIO(), io.StringIO()
        code = run(list(argv), layout, out=out, err=err, client=client, interactive=False, **kwargs)
        return code, out.getvalue(), err.getvalue()

    return cli, layout, supervisor, client, http


def test_help_lists_every_category_and_no_args_without_terminal_prints_help(term):
    cli, *_ = term
    code, out, _ = cli("--help")
    assert code == 0
    for category in ("status", "core", "integracao", "rede", "modo", "historico", "atualizar", "backup", "logs", "painel", "configurar", "menu"):
        assert category in out
    code, out, _ = cli()
    assert code == 0 and "NETRA no terminal" in out                      # sem terminal interativo: ajuda, não menu travado


def test_status_and_json_output_are_consistent(term):
    cli, *_ = term
    code, out, _ = cli("--sem-cor", "status")
    assert code == 0 and "Core: parado" in out and "somente leitura" in out and "PFSENSE" in out and "UNIFI" in out
    assert "\x1b" not in out
    code, out, _ = cli("--json", "status")
    data = json.loads(out)
    assert data["state"]["core"]["running"] is False and data["mode"]["mode"] == "read_only" and {r["name"] for r in data["integrations"]} == {"pfsense", "unifi"}


def test_core_requires_setup_then_logs_and_history_work(term):
    cli, layout, supervisor, *_ = term
    code, _, err = cli("core", "iniciar")
    assert code == 1 and "configuração inicial" in err and supervisor.started == 0
    assert cli("--sem-cor", "core", "status")[1].startswith("* Core: parado")
    assert "linha 1" in cli("logs", "--linhas", "5")[1]
    assert cli("logs", "--linhas", "0")[0] == 1
    assert "Nenhuma ação executada" in cli("--sem-cor", "historico")[1]


def test_mode_needs_explicit_confirmation_and_panic_returns_to_read_only(term):
    cli, *_ = term
    code, _, err = cli("modo", "interacao", "--acao-id", "pfsense.wol.send")
    assert code == 1 and "--confirmo" in err
    code, out, _ = cli("--sem-cor", "modo", "interacao", "--acao-id", "pfsense.wol.send", "--confirmo")
    assert code == 0 and "INTERAÇÃO" in out and "[x] pfsense.wol.send" in out
    code, out, _ = cli("--sem-cor", "modo", "leitura")
    assert code == 0 and "somente leitura" in out and "[x]" not in out
    assert cli("modo", "interacao", "--acao-id", "inexistente", "--confirmo")[0] == 1


def test_integration_commands_validate_arguments_and_connect_with_pinned_identity(term, monkeypatch):
    cli, layout, *_ = term
    assert cli("integracao", "conectar", "pfsense")[0] == 1                                     # falta --url
    assert cli("integracao", "relatorio")[0] == 1                                              # falta o tipo
    with FakeEquipment(layout.home, pfsense_routes(), header="X-API-Key") as lab:
        monkeypatch.setenv("KEY_TESTE", KEY)
        code, out, err = cli("--sem-cor", "integracao", "conectar", "pfsense", "--url", lab.url, "--pin", lab.fingerprint, "--segredo-env", "KEY_TESTE")
        assert code == 0 and "Conectado" in out and "gateways: 2" in out, err
        assert KEY not in out + err
        code, out, _ = cli("--sem-cor", "integracao", "testar")
        assert code == 0 and "PFSENSE" in out and "ok" in out and "não configurado" in out or "UNIFI" in out
        assert "conectado" in cli("--sem-cor", "integracao", "listar")[1]
        code, out, _ = cli("--sem-cor", "rede")
        assert code == 0 and "WAN_EXEMPLO" in out
        code, _, err = cli("integracao", "conectar", "pfsense", "--url", lab.url, "--pin", "AA" * 32, "--segredo-env", "KEY_TESTE")
        assert code == 1 and "não confere" in err                                               # identidade errada: nada enviado
        assert "removida" in cli("--sem-cor", "integracao", "remover", "pfsense", "--sim")[1]
    assert CredentialVault(layout.integrations).get("pfsense") is None


def test_backup_and_update_states(term, monkeypatch):
    cli, layout, *_ = term
    layout.database.parent.mkdir(parents=True, exist_ok=True)
    assert "Pasta:" in cli("backup", "listar")[1]
    code, out, err = cli("--json", "atualizar", "estado")
    assert code == 0 and json.loads(out)["current"]


def test_update_text_does_not_claim_up_to_date_when_the_check_failed():
    from app.tui.commands import text_atualizar

    ui = Ui()
    rows = text_atualizar(ui, {"current": "0.2.3", "available": False, "latest": None, "error": "rate_limited", "enabled": True})
    assert any("Não foi possível verificar" in row for row in rows)


# ---------- menu ----------
def keys_from(*sequence):
    iterator = iter(sequence)
    return lambda: next(iterator, "esc")


def run_menu(client, *sequence, color=False):
    out = io.StringIO()
    Menu(client, Ui(color=color, unicode=color, width=80), out, keys=keys_from(*sequence), ask=lambda prompt="": "").run()
    return out.getvalue()


def test_menu_shortcuts_arrows_and_submenus(term):
    *_, client, _ = term
    screen = run_menu(client, "s", "x", "q")                                 # atalho S abre o status; tecla qualquer volta; Q sai
    assert "NETRA" in screen and "Core: parado" in screen and "[S] Status geral" in screen
    screen = run_menu(client, "down", "enter", "x", "esc")                    # seta + Enter abre "Rede ao vivo"
    assert "pfSense não conectado" in screen
    screen = run_menu(client, "c", "s", "x", "v", "q")                        # submenu Core → Ver estado → voltar
    assert "Core" in screen and "[I] Iniciar" in screen and "parado" in screen
    screen = run_menu(client, "m", "k", "x", "v", "q")                        # kill switch pelo menu
    assert "somente leitura" in screen


def test_menu_shows_errors_instead_of_crashing_and_interaction_needs_typed_confirmation(term):
    cli, layout, supervisor, client, http = term
    screen = run_menu(client, "c", "i", "x", "v", "q")                        # iniciar sem configuração inicial
    assert "configuração inicial" in screen
    out = io.StringIO()
    answers = iter(["pfsense.wol.send", "nao"])
    Menu(client, Ui(width=80), out, keys=keys_from("m", "a", "x", "v", "q"), ask=lambda prompt="": next(answers, "")).run()
    assert "Nada foi alterado" in out.getvalue()
    assert client.call("GET", "/api/mode")["mode"] == "read_only"            # sem digitar ENTENDI, o modo não muda


def test_menu_uses_colors_and_unicode_only_when_supported(term):
    *_, client, _ = term
    colored = run_menu(client, "q", color=True)
    assert "\x1b[" in colored and "›" in colored
    plain = run_menu(client, "q", color=False)
    assert "\x1b[" not in plain and "›" not in plain and ">" in plain
    assert "\x1b[" not in ESC.sub("", colored)


# ---------- terminal e cliente ----------
def test_ansi_helpers_degrade_gracefully():
    assert not ansi.color_supported(io.StringIO()) and not ansi.color_supported(type("T", (), {"isatty": lambda s: True})(), {"NO_COLOR": "1"})
    assert not ansi.color_supported(type("T", (), {"isatty": lambda s: True})(), {"TERM": "dumb"})
    assert ansi.color_supported(type("T", (), {"isatty": lambda s: True})(), {"TERM": "xterm-256color"})
    assert ansi.visible("\x1b[1mabc\x1b[0m") == 3
    ui = Ui(color=False, unicode=False, width=40)
    framed = ui.framed(["linha"], "Título")
    assert framed[0].startswith("+") and all(len(row) == 40 for row in framed) and "|" in framed[1]
    long_lines = Ui(width=40).framed(["x" * 200])
    assert all(len(row) == 40 for row in long_lines)                           # nunca estoura a largura do terminal


def test_client_reports_central_down_and_http_errors(tmp_path):
    layout = Layout(tmp_path / "h")
    layout.ensure()
    with pytest.raises(CliError, match="não está em execução"):
        CentralClient(layout, spawn=False).call("GET", "/api/state")
    broken = CentralClient(layout, transport=lambda m, p, b: (500, {"error": "falhou"}))
    with pytest.raises(CliError, match="falhou"):
        broken.call("GET", "/x")


def test_stop_central_command_and_endpoint(term, tmp_path):
    cli, layout, supervisor, client, http = term
    assert cli("encerrar")[0] == 1                                            # sem parada configurada: erro claro, nunca exceção
    stopped = []
    app = create_console_app(layout, TOKEN, supervisor, create_engine(layout.database_url), stop=lambda: stopped.append(1))
    app.state.port = PORT
    other = TestClient(app, base_url=f"http://127.0.0.1:{PORT}")
    other.cookies.set("netra_console", TOKEN)
    other.headers.update({"X-Netra-Console": "1"})
    assert other.post("/api/central/stop").json() == {"stopping": True}
    anonymous = TestClient(app, base_url=f"http://127.0.0.1:{PORT}")
    anonymous.headers.update({"X-Netra-Console": "1"})
    assert anonymous.post("/api/central/stop").status_code == 401           # exige o token da Central


def test_core_port_can_be_overridden_safely(monkeypatch):
    from app.console import supervisor

    for value, expected in (("18443", 18443), ("80", 8443), ("abc", 8443), ("70000", 8443)):
        monkeypatch.setenv("NETRA_CORE_PORT", value)
        assert supervisor._core_port() == expected
    monkeypatch.delenv("NETRA_CORE_PORT")
    assert supervisor._core_port() == 8443
