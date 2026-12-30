"""``netra diagnostico``: cada verificação com situações boas, de aviso e de problema (dados sintéticos)."""

import os
import time
from datetime import datetime, timedelta, timezone

import pytest

from app import tls_setup
from app.paths import Layout
from app.tui import diagnostics
from app.tui.ansi import Ui
from app.tui.commands import text_diagnostico
from tests.test_tui import term  # noqa: F401  (fixture reutilizada)


class StubClient:
    def __init__(self, layout, *, initialized=True, core=(True, True), integrations=None, mode="read_only", update=None):
        self.layout = layout
        running, healthy = core
        self.answers = {
            "/api/state": {"version": "9.9.9", "setup": {"initialized": initialized}, "core": {"running": running, "healthy": healthy, "port": 8443}},
            "/api/integrations": {"data": integrations if integrations is not None else [
                {"name": "pfsense", "state": "connected", "version": "2.7"}, {"name": "unifi", "state": "not_configured", "version": None}]},
            "/api/mode": {"mode": mode, "enabled": ["a", "b"] if mode == "interactive" else []},
            "/api/update": update or {"available": False, "latest": None, "error": None},
        }

    def call(self, method, path, body=None):
        return self.answers[path]


def by_name(rows):
    return {r["name"]: r for r in rows}


@pytest.fixture()
def layout(tmp_path):
    layout = Layout(tmp_path / "home")
    layout.ensure()
    layout.integrations.mkdir(exist_ok=True, mode=0o700)
    return layout


def test_healthy_installation_reports_ok_and_warns_only_about_missing_backup(layout):
    tls_setup.generate(layout.tls, ["127.0.0.1"])
    rows = by_name(diagnostics.collect(StubClient(layout)))
    assert rows["Central"]["level"] == "ok" and "9.9.9" in rows["Central"]["detail"]
    assert rows["Permissões"]["level"] == "ok" and rows["Certificado do Core"]["level"] == "ok" and rows["Core"]["level"] == "ok"
    assert rows["Backup"]["level"] == "warn" and "netra backup criar" in rows["Backup"]["hint"]
    assert rows["Integração pfsense"]["level"] == "ok" and rows["Integração unifi"]["level"] == "warn"
    assert rows["Modo de operação"]["level"] == "ok" and rows["Atualizações"]["level"] == "ok"
    summary = diagnostics.summary(list(rows.values()))
    assert summary["healthy"] is True and summary["problems"] == 0 and summary["warnings"] == 2


def test_loose_permissions_are_a_problem_on_posix(layout):
    if os.name != "posix":
        pytest.skip("permissões POSIX")
    layout.integrations.chmod(0o755)
    (layout.integrations / "vault.key").write_bytes(b"x" * 32)
    (layout.integrations / "vault.key").chmod(0o644)
    row = by_name(diagnostics.collect(StubClient(layout)))["Permissões"]
    assert row["level"] == "bad" and "vault.key" in row["detail"] and "chmod" in row["hint"]


def make_cert(directory, days):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "teste")])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(1)
            .not_valid_before(now - timedelta(days=400)).not_valid_after(now + timedelta(days=days)).sign(key, hashes.SHA256()))
    directory.mkdir(parents=True, exist_ok=True)
    (directory / tls_setup.CERT_NAME).write_bytes(cert.public_bytes(serialization.Encoding.PEM))


@pytest.mark.parametrize("days,level", [(-5, "bad"), (10, "warn"), (365, "ok")])
def test_certificate_expiry_levels(layout, days, level):
    make_cert(layout.tls, days)
    assert by_name(diagnostics.collect(StubClient(layout)))["Certificado do Core"]["level"] == level


def test_missing_and_unreadable_certificate(layout):
    assert by_name(diagnostics.collect(StubClient(layout)))["Certificado do Core"]["level"] == "warn"
    layout.tls.mkdir(exist_ok=True)
    (layout.tls / tls_setup.CERT_NAME).write_text("isto não é um certificado")
    assert by_name(diagnostics.collect(StubClient(layout)))["Certificado do Core"]["level"] == "bad"


@pytest.mark.parametrize("free_mb,level", [(50, "bad"), (300, "warn"), (5000, "ok")])
def test_disk_space_levels(layout, monkeypatch, free_mb, level):
    usage = type("U", (), {"free": free_mb * 1024 * 1024})()
    monkeypatch.setattr(diagnostics.shutil, "disk_usage", lambda path: usage)
    assert by_name(diagnostics.collect(StubClient(layout)))["Espaço em disco"]["level"] == level


def test_backup_age(layout):
    recent = layout.backups / "netra-recente.nbk"
    recent.write_bytes(b"x")
    assert by_name(diagnostics.collect(StubClient(layout)))["Backup"]["level"] == "ok"
    old = time.time() - 40 * 86400
    os.utime(recent, (old, old))
    row = by_name(diagnostics.collect(StubClient(layout)))["Backup"]
    assert row["level"] == "warn" and "40 dias" in row["detail"]


def test_core_integration_mode_and_update_states(layout):
    stopped = by_name(diagnostics.collect(StubClient(layout, core=(False, False))))["Core"]
    assert stopped["level"] == "bad" and "netra core iniciar" in stopped["hint"]
    assert by_name(diagnostics.collect(StubClient(layout, core=(True, False))))["Core"]["level"] == "warn"
    pending = by_name(diagnostics.collect(StubClient(layout, initialized=False)))
    assert pending["Configuração inicial"]["level"] == "warn" and "Core" not in pending
    broken = by_name(diagnostics.collect(StubClient(layout, integrations=[{"name": "unifi", "state": "credential_rejected", "state_text": "credencial recusada"}])))
    assert broken["Integração unifi"]["level"] == "bad" and "credencial recusada" in broken["Integração unifi"]["detail"]
    mode = by_name(diagnostics.collect(StubClient(layout, mode="interactive")))["Modo de operação"]
    assert mode["level"] == "warn" and "2 ações" in mode["detail"] and "netra modo leitura" in mode["hint"]
    offline = by_name(diagnostics.collect(StubClient(layout, update={"available": False, "latest": None, "error": "offline"})))["Atualizações"]
    assert offline["level"] == "warn" and "offline" in offline["detail"]
    news = by_name(diagnostics.collect(StubClient(layout, update={"available": True, "latest": {"version": "1.2.3"}, "error": None})))["Atualizações"]
    assert news["level"] == "warn" and "1.2.3" in news["detail"]


def test_command_text_json_and_menu_entry(term):  # noqa: F811
    cli, layout, supervisor, client, http = term
    code, out, _ = cli("--sem-cor", "diagnostico")
    assert code == 0 and "Central" in out and "Core" in out and "aviso(s)" in out
    import json

    data = json.loads(cli("--json", "diagnostico")[1])
    assert {"checks", "ok", "warnings", "problems", "healthy"} <= set(data)
    text = text_diagnostico(Ui(), {"checks": [{"level": "bad", "name": "X", "detail": "falhou", "hint": "faça Y"}], "ok": 0, "warnings": 0, "problems": 1, "healthy": False})
    assert any("→ faça Y" in line for line in text) and "problema(s)" in text[-1] and "Há problemas" in text[-1]
    from tests.test_tui import run_menu

    screen = run_menu(client, "d", "x", "q")
    assert "[D] Diagnóstico da instalação" in screen and "aviso(s)" in screen
