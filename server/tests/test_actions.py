import json
import os
import re
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient
from jsonschema import RefResolver
from openapi_schema_validator import OAS30Validator
from sqlalchemy import select, update
from sqlalchemy.orm import sessionmaker

from app.actions.catalog import CATALOG
from app.actions.engine import ActionEngine
from app.actions.mode import ModeStore
from app.api.actions import get_action_engine
from app.core.credentials import hash_password
from app.core.sessions import create_session
from app.db import get_db
from app.integrations.errors import Unreachable
from app.integrations.http import ActionClient, ActionNotAllowed, ReadOnlyClient
from app.integrations.vault import CredentialVault, Entry
from app.main import app
from app.models import ActionExecution, AuditAction, AuditEvent, AuditResult, User, UserRole
from tests.fake_equipment import DEV1, KEY, FakeEquipment, PfLab, UnifiLab

SPEC = yaml.safe_load((Path(__file__).resolve().parents[2] / "contracts" / "openapi.yaml").read_text())
PASSWORD = "senha-de-teste-forte-1"
ACTION_KEY = "CHAVE-DE-ACAO-FALSA-456"


def validate(name, data):
    OAS30Validator(SPEC["components"]["schemas"][name], resolver=RefResolver.from_schema(SPEC)).validate(data)


class Clock:
    def __init__(self):
        self.now = 1000.0

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class Lab:
    """Banco real + UniFi e pfSense falsos + motor em modo síncrono, com relógio controlado."""

    def __init__(self, tmp_path, migrated_engine, stack):
        self.factory = sessionmaker(bind=migrated_engine, expire_on_commit=False)
        self.unifi_lab, self.pf_lab, self.clock = UnifiLab(), PfLab(), Clock()
        self.unifi = stack.enter_context(FakeEquipment(tmp_path / "u", self.unifi_lab.routes(), post_routes=self.unifi_lab.post_routes()))
        self.pf = stack.enter_context(FakeEquipment(tmp_path / "p", self.pf_lab.routes(), header="X-API-Key", post_routes=self.pf_lab.post_routes()))
        self.vault = CredentialVault(tmp_path / "vault")
        self.vault.put("unifi", Entry("unifi", self.unifi.url, self.unifi.fingerprint, KEY))
        self.vault.put("pfsense", Entry("pfsense", self.pf.url, self.pf.fingerprint, KEY))
        self.mode = ModeStore(tmp_path / "mode.json")
        self.engine = ActionEngine(self.vault, self.mode, self.factory, timeout=3, clock=self.clock.time, sleep=self.clock.sleep, background=False)
        with self.factory() as db:
            db.add_all([User(username="admin", password_hash=hash_password(PASSWORD), role=UserRole.admin),
                        User(username="viewer", password_hash=hash_password(PASSWORD), role=UserRole.viewer)])
            db.commit()
            admin = db.execute(select(User).where(User.username == "admin")).scalar_one()
            viewer = db.execute(select(User).where(User.username == "viewer")).scalar_one()
            self.admin_auth = {"Authorization": "Bearer " + create_session(db, admin).access_token}
            self.viewer_auth = {"Authorization": "Bearer " + create_session(db, viewer).access_token}
        self.n = 0

    def allow(self, *ids, mode="interactive"):
        self.mode.write(mode, list(ids))

    def action_key(self, integration):
        server = self.unifi if integration == "unifi" else self.pf
        self.vault.put(f"{integration}-actions", Entry(integration, server.url, server.fingerprint, KEY))

    def key(self):
        self.n += 1
        return f"idem-{self.n:04d}-abcdefghijkl"


@pytest.fixture()
def lab(tmp_path, migrated_engine):
    with ExitStack() as stack:
        env = Lab(tmp_path, migrated_engine, stack)

        def override_db():
            with env.factory() as db:
                yield db

        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[get_action_engine] = lambda: env.engine
        try:
            with TestClient(app) as client:
                env.client = client
                yield env
        finally:
            app.dependency_overrides.pop(get_db, None)
            app.dependency_overrides.pop(get_action_engine, None)


def preview(lab, action, params, auth=None):
    return lab.client.post("/api/v1/actions/preview", json={"action_id": action, "params": params}, headers=auth or lab.admin_auth)


def execute(lab, preview_id, password=PASSWORD, confirm=None, key=None, auth=None):
    body = {"preview_id": preview_id, "password": password, "idempotency_key": key or lab.key()}
    if confirm is not None:
        body["confirm_text"] = confirm
    return lab.client.post("/api/v1/actions/execute", json=body, headers=auth or lab.admin_auth)


def rows(lab):
    with lab.factory() as db:
        return db.execute(select(ActionExecution).order_by(ActionExecution.created_at)).scalars().all()


# ---------- modo e kill switch ----------
def test_default_is_read_only_and_everything_is_denied(lab):
    status = lab.client.get("/api/v1/actions/status", headers=lab.viewer_auth)
    validate("ActionsStatus", status.json())
    assert status.json()["mode"] == "read_only" and not any(a["enabled"] for a in status.json()["actions"])
    assert preview(lab, "unifi.device.restart", {"device_id": DEV1}).json()["error"]["code"] == "actions_disabled"
    assert lab.unifi.requests == [] and lab.unifi.posts == []


def test_enabled_list_is_per_action_and_requires_interactive_mode(lab):
    lab.allow("pfsense.wol.send", mode="read_only")                       # lista preenchida, mas modo somente leitura
    assert preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:01", "interface": "lan"}).status_code == 403
    lab.allow("pfsense.wol.send")
    assert preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:01", "interface": "lan"}).status_code == 200
    assert preview(lab, "unifi.device.restart", {"device_id": DEV1}).status_code == 403     # não habilitada


def test_mode_file_fails_closed(tmp_path, monkeypatch):
    store = ModeStore(tmp_path / "m.json")
    assert store.read().mode == "read_only"
    for broken in ("{", '{"mode": "interactive", "enabled": "tudo"}', '{"mode": "interactive", "enabled": [1]}', "[]", '{"mode": 5}'):
        (tmp_path / "m.json").write_text(broken)
        assert not store.read().interactive, broken
    store.write("interactive", ["pfsense.wol.send"])
    assert store.read().allows("pfsense.wol.send") and not store.read().allows("outra")
    monkeypatch.setenv("NETRA_FORCE_READ_ONLY", "1")                        # kill switch por ambiente vence o arquivo
    assert not store.read().interactive
    assert oct((tmp_path / "m.json").stat().st_mode & 0o777) == "0o600"


def test_kill_switch_between_preview_and_execute_blocks_the_action(lab):
    lab.allow("pfsense.wol.send")
    lab.action_key("pfsense")
    view = preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:01", "interface": "lan"}).json()
    lab.allow(mode="read_only")                                              # operador aciona o kill switch
    assert execute(lab, view["preview_id"]).status_code == 403
    assert lab.pf.posts == []


# ---------- autorização e reautenticação ----------
def test_requires_admin_scope_and_session(lab):
    lab.allow("pfsense.wol.send")
    assert lab.client.post("/api/v1/actions/preview", json={"action_id": "pfsense.wol.send", "params": {}}).status_code == 401
    assert preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:01", "interface": "lan"}, auth=lab.viewer_auth).status_code == 403
    assert lab.client.get("/api/v1/actions/executions", headers=lab.viewer_auth).status_code == 403
    assert lab.client.get("/api/v1/actions/status", headers=lab.viewer_auth).status_code == 200   # só leitura do estado


def test_wrong_password_is_denied_audited_rate_limited_and_never_reaches_equipment(lab):
    lab.allow("pfsense.wol.send")
    lab.action_key("pfsense")
    view = preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:01", "interface": "lan"}).json()
    for _ in range(5):
        response = execute(lab, view["preview_id"], password="errada")
        assert response.status_code == 403 and response.json()["error"]["code"] == "reauth_failed"
    blocked = execute(lab, view["preview_id"], password=PASSWORD)                 # até a senha certa é barrada na janela
    assert blocked.status_code == 429 and blocked.json()["error"]["code"] == "rate_limited"
    assert lab.pf.posts == [] and rows(lab) == []
    with lab.factory() as db:
        denied = db.execute(select(AuditEvent).where(AuditEvent.resource_type == "action", AuditEvent.result == AuditResult.denied)).scalars().all()
        assert len(denied) == 5 and all(e.action == AuditAction.config_change for e in denied)
        db.execute(update(AuditEvent).values(created_at=datetime.now(timezone.utc) - timedelta(minutes=10)))
        db.commit()
    assert execute(lab, view["preview_id"], password=PASSWORD).status_code == 200  # a janela passou


def test_preview_is_single_use_bound_to_user_and_expires(lab):
    lab.allow("pfsense.wol.send")
    lab.action_key("pfsense")
    view = preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:01", "interface": "lan"}).json()
    other = lab.client.post("/api/v1/actions/execute", headers=lab.viewer_auth, json={"preview_id": view["preview_id"], "password": PASSWORD, "idempotency_key": lab.key()})
    assert other.status_code == 403                                                # outro usuário nem chega ao motor
    assert execute(lab, "inexistente-123456").json()["error"]["code"] == "preview_not_found"
    assert execute(lab, view["preview_id"]).status_code == 200
    assert execute(lab, view["preview_id"]).json()["error"]["code"] == "preview_not_found"   # uso único
    view2 = preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:02", "interface": "lan"}).json()
    lab.clock.now += 121
    assert execute(lab, view2["preview_id"]).json()["error"]["code"] == "preview_not_found"  # expirou
    assert len(lab.pf.posts) == 1


# ---------- UniFi ----------
def test_unifi_restart_is_t2_requires_typed_name_and_is_verified(lab):
    lab.allow("unifi.device.restart")
    lab.action_key("unifi")
    view = preview(lab, "unifi.device.restart", {"device_id": DEV1}).json()
    validate("ActionPreview", view)
    assert view["tier"] == "T2" and view["requires_typed_confirmation"] and view["target_label"] == "SW-CORE-EXEMPLO" and view["ok"]
    wrong = execute(lab, view["preview_id"], confirm="sw-core-exemplo")             # diferença de caixa conta
    assert wrong.status_code == 400 and wrong.json()["error"]["code"] == "confirmation_mismatch" and lab.unifi.posts == []
    done = execute(lab, view["preview_id"], confirm="SW-CORE-EXEMPLO")
    assert done.status_code == 200
    validate("ActionExecution", done.json())
    assert lab.unifi.posts == [(f"/proxy/network/integration/v1/sites/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa/devices/{DEV1}/actions", {"action": "RESTART"})]
    final = lab.client.get(f"/api/v1/actions/executions/{done.json()['id']}", headers=lab.admin_auth).json()
    assert final["status"] == "verified" and final["finished_at"] and "voltou" in final["detail"]
    assert KEY not in json.dumps(final) and ACTION_KEY not in json.dumps(final)
    with lab.factory() as db:
        audit = db.execute(select(AuditEvent).where(AuditEvent.resource_id == done.json()["id"])).scalars().one()
        assert audit.action == AuditAction.config_change and audit.result == AuditResult.success


def test_unifi_restart_unverified_when_device_never_returns(lab):
    lab.allow("unifi.device.restart")
    lab.action_key("unifi")
    lab.unifi_lab.polls = -10_000                       # nunca volta a "online com uptime baixo" dentro do tempo
    lab.unifi.routes[f"/proxy/network/integration/v1/sites/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa/devices/{DEV1}/statistics/latest"] = lambda q: {"uptimeSec": 86400}
    view = preview(lab, "unifi.device.restart", {"device_id": DEV1}).json()
    done = execute(lab, view["preview_id"], confirm=view["target_label"])
    final = lab.client.get(f"/api/v1/actions/executions/{done.json()['id']}", headers=lab.admin_auth).json()
    assert final["status"] == "unverified" and "Não foi possível confirmar" in final["detail"]


def test_unifi_power_cycle_validates_port_and_sends_exact_body(lab):
    lab.allow("unifi.port.powercycle")
    lab.action_key("unifi")
    for bad in (0, 129, "3", True):
        r = preview(lab, "unifi.port.powercycle", {"device_id": DEV1, "port": bad})
        assert r.status_code in (400, 422) or not r.json().get("ok", False), bad
    assert preview(lab, "unifi.port.powercycle", {"device_id": "../x", "port": 3}).status_code == 400
    view = preview(lab, "unifi.port.powercycle", {"device_id": DEV1, "port": 3}).json()
    assert view["tier"] == "T1" and not view["requires_typed_confirmation"] and view["target_label"] == "SW-CORE-EXEMPLO · porta 3"
    done = execute(lab, view["preview_id"])
    assert done.json()["status"] == "sent" and lab.unifi_lab.power_cycles == ["POWER_CYCLE"]
    assert lab.unifi.posts[0][1] == {"action": "POWER_CYCLE"}


def test_unknown_device_and_offline_device_are_not_executable(lab):
    lab.allow("unifi.device.restart")
    lab.action_key("unifi")
    assert preview(lab, "unifi.device.restart", {"device_id": "dddddddd-dddd-4ddd-8ddd-dddddddddddd"}).json()["error"]["code"] == "target_not_found"
    lab.unifi.routes[f"/proxy/network/integration/v1/sites/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa/devices/{DEV1}"] = lambda q: {"name": "SW", "state": "OFFLINE"}
    view = preview(lab, "unifi.device.restart", {"device_id": DEV1}).json()
    assert view["ok"] is False and view["preview_id"] is None and any("offline" in r for r in view["reasons"])
    assert lab.unifi.posts == []


# ---------- pfSense ----------
def test_pfsense_service_restart_allowlist_and_verification(lab):
    lab.allow("pfsense.service.restart")
    lab.action_key("pfsense")
    for bad in ("sshd", "../etc", "nginx", ""):
        assert preview(lab, "pfsense.service.restart", {"service": bad}).status_code == 400, bad
    missing = preview(lab, "pfsense.service.restart", {"service": "ntpd"}).json()
    assert missing["ok"] is False and lab.pf.posts == []                              # permitido, mas ausente no firewall
    view = preview(lab, "pfsense.service.restart", {"service": "unbound"}).json()
    assert view["unvalidated"] and view["ok"]
    done = execute(lab, view["preview_id"])
    assert lab.pf.posts == [("/api/v2/status/service", {"name": "unbound", "action": "restart"})]
    assert lab.client.get(f"/api/v1/actions/executions/{done.json()['id']}", headers=lab.admin_auth).json()["status"] == "verified"


def test_wake_on_lan_validates_mac_and_sends_exact_body(lab):
    lab.allow("pfsense.wol.send")
    lab.action_key("pfsense")
    for mac in ("zz:bb:cc:dd:ee:01", "aa:bb:cc", "00:00:00:00:00:00", "ff:ff:ff:ff:ff:ff", "aa:bb:cc:dd:ee:01; rm"):
        assert preview(lab, "pfsense.wol.send", {"mac": mac, "interface": "lan"}).status_code == 400, mac
    assert preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:01", "interface": "LAN; x"}).status_code == 400
    view = preview(lab, "pfsense.wol.send", {"mac": "AA-BB-CC-DD-EE-01", "interface": "lan"}).json()
    done = execute(lab, view["preview_id"])
    assert done.json()["status"] == "sent" and lab.pf_lab.wol == [{"interface": "lan", "mac_addr": "aa:bb:cc:dd:ee:01"}]


def test_pfsense_reboot_is_t2_with_typed_confirmation_and_tight_limits(lab):
    lab.allow("pfsense.system.reboot")
    lab.action_key("pfsense")
    view = preview(lab, "pfsense.system.reboot", {}).json()
    assert view["tier"] == "T2" and view["target_label"] == "pfSense (firewall)" and "internet" in view["impact"]
    assert execute(lab, view["preview_id"], confirm="reiniciar").status_code == 400 and lab.pf.posts == []
    done = execute(lab, view["preview_id"], confirm="pfSense (firewall)")
    assert done.status_code == 200 and lab.pf.posts == [("/api/v2/diagnostics/reboot", {})]
    assert lab.client.get(f"/api/v1/actions/executions/{done.json()['id']}", headers=lab.admin_auth).json()["status"] == "verified"
    again = preview(lab, "pfsense.system.reboot", {}).json()
    assert again["ok"] is False and any("Aguarde" in r for r in again["reasons"])    # cooldown de 1 h


# ---------- limites, idempotência, concorrência ----------
def test_cooldown_hourly_limit_and_idempotency(lab):
    lab.allow("pfsense.wol.send")
    lab.action_key("pfsense")
    mac = "aa:bb:cc:dd:ee:01"
    first = preview(lab, "pfsense.wol.send", {"mac": mac, "interface": "lan"}).json()
    key = lab.key()
    one = execute(lab, first["preview_id"], key=key)
    assert one.status_code == 200 and len(lab.pf.posts) == 1
    repeat = execute(lab, "qualquer-coisa-123", key=key)                              # mesma chave: devolve o resultado anterior
    assert repeat.status_code == 200 and repeat.json()["id"] == one.json()["id"] and len(lab.pf.posts) == 1
    blocked = preview(lab, "pfsense.wol.send", {"mac": mac, "interface": "lan"}).json()  # cooldown no mesmo alvo
    assert blocked["ok"] is False and blocked["preview_id"] is None
    for i in range(2, CATALOG["pfsense.wol.send"].hourly_limit + 1):                 # alvos diferentes até o limite por hora
        view = preview(lab, "pfsense.wol.send", {"mac": f"aa:bb:cc:dd:ee:{i:02x}", "interface": "lan"}).json()
        assert execute(lab, view["preview_id"]).status_code == 200
    over = preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:ff", "interface": "lan"}).json()
    assert execute(lab, over["preview_id"]).json()["error"]["code"] == "hourly_limit"
    assert len(lab.pf.posts) == CATALOG["pfsense.wol.send"].hourly_limit


def test_busy_target_is_refused(lab):
    lab.allow("pfsense.wol.send")
    lab.action_key("pfsense")
    view = preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:01", "interface": "lan"}).json()
    lab.engine._busy.add("pfsense.wol.send:aa:bb:cc:dd:ee:01")
    assert execute(lab, view["preview_id"]).json()["error"]["code"] == "busy" and lab.pf.posts == []


def test_invalid_idempotency_key_and_unknown_action(lab):
    lab.allow("pfsense.wol.send")
    assert execute(lab, "x" * 20, key="curta").status_code in (400, 422)
    assert preview(lab, "formatar.tudo", {}).json()["error"]["code"] == "unknown_action"
    assert preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:01", "interface": "lan", "extra": "x"}).status_code == 400


# ---------- credenciais e falhas do equipamento ----------
def test_missing_action_credential_blocks_before_anything_is_written(lab):
    lab.allow("pfsense.wol.send")
    view = preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:01", "interface": "lan"}).json()
    r = execute(lab, view["preview_id"])
    assert r.status_code == 409 and r.json()["error"]["code"] == "action_credential_missing"
    assert rows(lab) == [] and lab.pf.posts == []
    status = lab.client.get("/api/v1/actions/status", headers=lab.admin_auth).json()
    assert {a["id"]: a["credential_configured"] for a in status["actions"]}["pfsense.wol.send"] is False


def test_equipment_failures_are_recorded_as_failed_without_leaking(lab):
    lab.allow("pfsense.wol.send", "unifi.port.powercycle")
    lab.vault.put("pfsense-actions", Entry("pfsense", lab.pf.url, lab.pf.fingerprint, "CHAVE-REVOGADA-XYZ"))
    view = preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:01", "interface": "lan"}).json()
    done = execute(lab, view["preview_id"])
    assert done.json()["status"] == "failed" and "recusada" in done.json()["detail"] and "CHAVE-REVOGADA" not in done.text
    # identidade trocada: nada é enviado
    lab.vault.put("pfsense-actions", Entry("pfsense", lab.pf.url, ":".join(["11"] * 32), KEY))
    view = preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:02", "interface": "lan"}).json()
    done = execute(lab, view["preview_id"])
    assert done.json()["status"] == "failed" and "identidade" in done.json()["detail"] and lab.pf.posts == []
    # falha não ocupa o cooldown: dá para tentar de novo
    lab.vault.put("pfsense-actions", Entry("pfsense", lab.pf.url, lab.pf.fingerprint, KEY))
    view = preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:02", "interface": "lan"}).json()
    assert view["ok"] and execute(lab, view["preview_id"]).json()["status"] == "sent"
    with lab.factory() as db:
        errors = db.execute(select(AuditEvent).where(AuditEvent.result == AuditResult.error)).scalars().all()
        assert len(errors) == 2


def test_executions_list_is_ordered_and_clean(lab):
    lab.allow("pfsense.wol.send")
    lab.action_key("pfsense")
    for i in (1, 2):
        view = preview(lab, "pfsense.wol.send", {"mac": f"aa:bb:cc:dd:ee:0{i}", "interface": "lan"}).json()
        execute(lab, view["preview_id"])
    data = lab.client.get("/api/v1/actions/executions?limit=5", headers=lab.admin_auth).json()
    validate("ActionExecutionList", data)
    assert [e["target_label"] for e in data["data"]] == ["aa:bb:cc:dd:ee:02 via lan", "aa:bb:cc:dd:ee:01 via lan"]
    assert PASSWORD not in json.dumps(data) and KEY not in json.dumps(data)
    assert lab.client.get("/api/v1/actions/executions/nao-existe", headers=lab.admin_auth).status_code == 404


# ---------- allowlist do cliente de escrita ----------
def test_action_client_only_sends_the_exact_allowlisted_request(tmp_path):
    with FakeEquipment(tmp_path / "u", {}, post_routes={"/ok": lambda b: (200, {}), "/outro": lambda b: (200, {})}) as eq:
        rule = ((re.compile(re.escape("/ok")), {"action": "X"}),)
        client = ActionClient(eq.url, header=("X-API-KEY", KEY), pin=eq.fingerprint, timeout=3, allowed=rule)
        client.post_json("/ok", {"action": "X"})
        for path, body in (("/outro", {"action": "X"}), ("/ok", {"action": "Y"}), ("/ok", {}), ("/ok", {"action": "X", "extra": 1}), ("/ok/../outro", {"action": "X"})):
            with pytest.raises(ActionNotAllowed):
                client.post_json(path, body)
        assert eq.posts == [("/ok", {"action": "X"})]
        assert not hasattr(ReadOnlyClient, "post_json") and not hasattr(ReadOnlyClient, "put_json")
        reader = ReadOnlyClient(eq.url, header=("X-API-KEY", KEY), pin=eq.fingerprint, timeout=3)
        with pytest.raises(Exception):
            reader.get_json("/ok")                    # GET numa rota só de POST: 405 do equipamento, nunca escrita
        wrong_pin = ActionClient(eq.url, header=("X-API-KEY", KEY), pin=":".join(["00"] * 32), timeout=3, allowed=rule)
        with pytest.raises(Exception):
            wrong_pin.post_json("/ok", {"action": "X"})
        assert len(eq.posts) == 1                     # identidade errada: a chave nem foi enviada


def test_catalog_never_offers_free_commands_or_destructive_operations():
    forbidden = ("halt", "shutdown", "command", "shell", "exec", "config", "restore", "user", "key", "factory", "adopt", "delete")
    for action in CATALOG.values():
        assert not any(word in action.id for word in forbidden), action.id
        assert action.tier in ("T1", "T2") and action.hourly_limit > 0 and action.cooldown_seconds > 0
    assert all(a.tier == "T2" for a in CATALOG.values() if a.id in ("unifi.device.restart", "pfsense.system.reboot"))


def test_executor_failure_while_resolving_is_a_clean_502(lab):
    lab.allow("unifi.port.powercycle")
    dead = Entry("unifi", "https://127.0.0.1:9", None, KEY)
    lab.vault.put("unifi", dead)
    r = preview(lab, "unifi.port.powercycle", {"device_id": DEV1, "port": 3})
    assert r.status_code == 502 and r.json()["error"]["code"] == Unreachable.state and "127.0.0.1" not in r.text


def test_no_secret_or_password_is_ever_logged(lab, caplog):
    lab.allow("pfsense.wol.send")
    lab.action_key("pfsense")
    with caplog.at_level("DEBUG"):
        view = preview(lab, "pfsense.wol.send", {"mac": "aa:bb:cc:dd:ee:01", "interface": "lan"}).json()
        execute(lab, view["preview_id"], password="errada-visivel-no-log?")
        execute(lab, view["preview_id"])
    text = caplog.text
    assert PASSWORD not in text and KEY not in text and "errada-visivel-no-log" not in text
    assert os.environ.get("NETRA_FORCE_READ_ONLY") is None
