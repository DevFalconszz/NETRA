"""Motor de ações. Ordem de defesa em ``execute`` (qualquer falha para sem tocar no equipamento):

modo de interação + ação habilitada → preview válido e do mesmo usuário → limite de tentativas de senha →
senha (reautenticação) → confirmação digitada (T2) → idempotência → cooldown e limite por hora → trava por alvo →
credencial de ação → registro "executing" → envio pelo cliente de allowlist exata → verificação posterior.
"""

import re
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.actions.catalog import CATALOG, PFSENSE_SERVICES, ActionDef
from app.actions.mode import ModeStore
from app.core.credentials import verify_password
from app.core.logging import trace_id_var
from app.integrations.errors import IntegrationError
from app.integrations.http import ActionClient, ReadOnlyClient
from app.integrations.pfsense import PfSenseAdapter
from app.integrations.unifi import UnifiAdapter
from app.integrations.vault import CredentialVault, Entry, VaultError
from app.models import ActionExecution, AuditAction, AuditEvent, AuditResult, User

PREVIEW_SECONDS = 120
AUTH_WINDOW_SECONDS = 300
AUTH_FAILURE_LIMIT = 5
TERMINAL = ("sent", "verified", "unverified", "failed")
_UUID = re.compile(r"[0-9A-Fa-f-]{8,64}\Z")
_MAC = re.compile(r"([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\Z")
_IFACE = re.compile(r"[a-z0-9_]{1,16}\Z")
_IDEMPOTENCY = re.compile(r"[A-Za-z0-9_-]{16,64}\Z")
HEADERS = {"unifi": "X-API-KEY", "pfsense": "X-API-Key"}


class ActionError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


@dataclass
class Target:
    id: str | None
    label: str
    checks: list[tuple[bool, str]]
    params: dict
    context: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return all(ok for ok, _ in self.checks)


@dataclass
class Preview:
    user_id: str
    action_id: str
    target: Target
    expires: float


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


class ActionEngine:
    def __init__(self, vault: CredentialVault, mode: ModeStore, session_factory: Callable[[], Session], *, timeout: float = 6.0,
                 clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep,
                 background: bool = True):
        self._vault, self._mode, self._factory, self._timeout = vault, mode, session_factory, timeout
        self._clock, self._sleep, self._background = clock, sleep, background
        self._previews: dict[str, Preview] = {}
        self._busy: set[str] = set()
        self._lock = threading.Lock()

    # ---------- estado ----------
    def status(self) -> dict:
        mode = self._mode.read()
        try:
            names = set(self._vault.names())
        except VaultError:
            names = set()
        return {"mode": mode.mode, "changed_at": mode.changed_at, "actions": [
            {"id": a.id, "integration": a.integration, "title": a.title, "tier": a.tier, "impact": a.impact, "params": list(a.params),
             "cooldown_seconds": a.cooldown_seconds, "hourly_limit": a.hourly_limit, "reversal": a.reversal, "verified": a.verified,
             "unvalidated": a.unvalidated, "enabled": mode.allows(a.id), "credential_configured": f"{a.integration}-actions" in names}
            for a in CATALOG.values()]}

    def _require_enabled(self, action_id: str) -> ActionDef:
        action = CATALOG.get(action_id)
        if action is None:
            raise ActionError(404, "unknown_action", "Ação desconhecida.")
        if not self._mode.read().allows(action_id):
            raise ActionError(403, "actions_disabled", "Ação indisponível: o computador do Core está em modo somente leitura ou não habilitou esta ação.")
        return action

    # ---------- leitura dos equipamentos / cliente de ação ----------
    def _entries(self, integration: str) -> tuple[Entry | None, Entry | None]:
        try:
            return self._vault.get(integration), self._vault.get(f"{integration}-actions")
        except VaultError:
            raise ActionError(500, "vault_error", "Cofre de credenciais indisponível.") from None

    def _reader(self, read: Entry | None, act: Entry | None) -> ReadOnlyClient:
        entry = read or act
        if entry is None:
            raise ActionError(409, "integration_not_configured", "A integração não está configurada no Core.")
        return ReadOnlyClient(entry.url, header=(HEADERS[entry.kind], entry.secret), pin=entry.pin, timeout=self._timeout)

    def _unifi(self) -> tuple[UnifiAdapter, str, Entry | None]:
        read, act = self._entries("unifi")
        base_entry = read or act
        adapter = UnifiAdapter(self._reader(read, act), site=(base_entry.options.get("site") if base_entry else None))
        adapter.detect()
        return adapter, adapter.site()["id"], act

    def _pfsense(self) -> tuple[PfSenseAdapter, Entry | None]:
        read, act = self._entries("pfsense")
        return PfSenseAdapter(self._reader(read, act)), act

    def _writer(self, act: Entry | None, rule_path: str, body: dict) -> ActionClient:
        if act is None:
            raise ActionError(409, "action_credential_missing", "Nenhuma chave de AÇÃO está configurada para este equipamento (Central de Comando).")
        return ActionClient(act.url, header=(HEADERS[act.kind], act.secret), pin=act.pin, timeout=self._timeout,
                            allowed=((re.compile(re.escape(rule_path)), body),))

    # ---------- resolução do alvo (somente leitura) ----------
    def _resolve(self, action: ActionDef, params: dict) -> Target:
        unknown = set(params) - set(action.params)
        if unknown or any(k not in params for k in action.params):
            raise ActionError(400, "invalid_params", "Parâmetros inválidos para esta ação.")
        try:
            if action.id in ("unifi.device.restart", "unifi.port.powercycle"):
                return self._resolve_unifi(action, params)
            if action.id == "pfsense.service.restart":
                return self._resolve_service(params)
            if action.id == "pfsense.wol.send":
                return self._resolve_wol(params)
            return self._resolve_reboot()
        except IntegrationError as error:
            raise ActionError(502, error.state, "Não foi possível consultar o equipamento agora.") from None

    def _resolve_unifi(self, action: ActionDef, params: dict) -> Target:
        device_id = str(params["device_id"])
        if not _UUID.fullmatch(device_id):
            raise ActionError(400, "invalid_params", "Identificador de dispositivo inválido.")
        port = None
        if action.id == "unifi.port.powercycle":
            if not isinstance(params["port"], int) or isinstance(params["port"], bool) or not 1 <= params["port"] <= 128:
                raise ActionError(400, "invalid_params", "Porta inválida (1 a 128).")
            port = params["port"]
        adapter, site_id, act = self._unifi()
        device = adapter.find_device(site_id, device_id)
        if device is None:
            raise ActionError(404, "target_not_found", "Dispositivo não encontrado no UniFi.")
        label = device["name"] if port is None else f"{device['name']} · porta {port}"
        checks = [(True, f"Dispositivo encontrado: {device['name']}"), (device["state"] == "online", f"Estado atual: {device['state']}")]
        if port is not None:
            checks.append((True, "Se a porta não for PoE, o UniFi recusará o pedido."))
        return Target(f"{device_id}" if port is None else f"{device_id}:{port}", label, checks, dict(params),
                      {"site_id": site_id, "device_id": device_id, "port": port, "base": adapter.base,
                       "uptime_before": device["uptime_seconds"], "name": device["name"]})

    def _resolve_service(self, params: dict) -> Target:
        name = str(params["service"])
        if name not in PFSENSE_SERVICES:
            raise ActionError(400, "target_not_allowed", "Este serviço não está na lista permitida.")
        adapter, _ = self._pfsense()
        present = any(s["name"] == name for s in adapter.services())
        return Target(name, name, [(present, "Serviço presente no pfSense" if present else "Serviço não encontrado no pfSense")],
                      dict(params), {"service": name})

    def _resolve_wol(self, params: dict) -> Target:
        mac, iface = str(params["mac"]), str(params["interface"]).lower()
        if not _MAC.fullmatch(mac) or not _IFACE.fullmatch(iface):
            raise ActionError(400, "invalid_params", "MAC ou interface inválidos.")
        normalized = mac.lower().replace("-", ":")
        if normalized in ("00:00:00:00:00:00", "ff:ff:ff:ff:ff:ff"):
            raise ActionError(400, "invalid_params", "MAC inválido para Wake-on-LAN.")
        return Target(normalized, f"{normalized} via {iface}", [(True, "Pacote será enviado pela interface informada")],
                      {"mac": normalized, "interface": iface}, {"mac": normalized, "interface": iface})

    def _resolve_reboot(self) -> Target:
        adapter, _ = self._pfsense()
        adapter.detect()
        return Target("pfsense", "pfSense (firewall)", [(True, "pfSense respondendo")], {}, {})

    # ---------- preview ----------
    def preview(self, db: Session, user: User, action_id: str, params: dict) -> dict:
        action = self._require_enabled(action_id)
        target = self._resolve(action, params)
        remaining = self._cooldown_remaining(db, action, target)
        ok = target.ok and remaining == 0
        reasons = [text for passed, text in target.checks if not passed]
        if remaining:
            reasons.append(f"Aguarde {remaining} s antes de repetir esta ação neste alvo.")
        view = {"ok": ok, "action_id": action.id, "title": action.title, "tier": action.tier, "target_label": target.label,
                "impact": action.impact, "reversal": action.reversal, "requires_typed_confirmation": action.tier == "T2",
                "unvalidated": action.unvalidated, "checks": [{"ok": passed, "text": text} for passed, text in target.checks],
                "reasons": reasons, "preview_id": None, "expires_in": 0}
        if ok:
            preview_id = secrets.token_urlsafe(18)
            with self._lock:
                now = self._clock()
                self._previews = {k: v for k, v in self._previews.items() if v.expires > now}
                if len(self._previews) >= 200:
                    self._previews.pop(next(iter(self._previews)))
                self._previews[preview_id] = Preview(user.id, action.id, target, now + PREVIEW_SECONDS)
            view.update(preview_id=preview_id, expires_in=PREVIEW_SECONDS)
        return view

    # ---------- limites ----------
    def _recent(self, db: Session, action_id: str, since: datetime):
        return select(ActionExecution).where(ActionExecution.action_id == action_id, ActionExecution.status != "failed",
                                             ActionExecution.created_at >= since)

    def _cooldown_remaining(self, db: Session, action: ActionDef, target: Target) -> int:
        now = datetime.now(timezone.utc)
        row = db.execute(self._recent(db, action.id, now - timedelta(seconds=action.cooldown_seconds))
                         .where(ActionExecution.target_id == target.id).order_by(ActionExecution.created_at.desc())).scalars().first()
        if row is None:
            return 0
        return max(0, int(action.cooldown_seconds - (now - _aware(row.created_at)).total_seconds()) + 1)

    def _hourly_count(self, db: Session, action: ActionDef) -> int:
        since = datetime.now(timezone.utc) - timedelta(hours=1)
        return db.execute(select(func.count()).select_from(self._recent(db, action.id, since).subquery())).scalar_one()

    # ---------- auditoria ----------
    def _audit(self, db: Session, user: User, resource_id: str, result: AuditResult) -> None:
        db.add(AuditEvent(actor_id=user.id, action=AuditAction.config_change, resource_type="action", resource_id=resource_id,
                          result=result, trace_id=trace_id_var.get()))
        db.commit()

    def _deny(self, db: Session, user: User, action_id: str, status: int, code: str, message: str) -> ActionError:
        self._audit(db, user, action_id, AuditResult.denied)
        return ActionError(status, code, message)

    def _view(self, row: ActionExecution) -> dict:
        action = CATALOG.get(row.action_id)
        return {"id": row.id, "action_id": row.action_id, "title": action.title if action else row.action_id,
                "target_label": row.target_label, "status": row.status, "detail": row.detail,
                "created_at": _aware(row.created_at), "finished_at": _aware(row.finished_at) if row.finished_at else None}

    # ---------- execução ----------
    def execute(self, db: Session, user: User, *, preview_id: str, password: str, confirm_text: str | None,
                idempotency_key: str) -> dict:
        if not _IDEMPOTENCY.fullmatch(idempotency_key or ""):
            raise ActionError(400, "invalid_params", "Chave de idempotência inválida (16 a 64 caracteres).")
        existing = db.execute(select(ActionExecution).where(ActionExecution.idempotency_key == idempotency_key)).scalars().first()
        if existing is not None:
            if existing.actor_id != user.id:
                raise ActionError(409, "idempotency_conflict", "Chave de idempotência já usada.")
            return self._view(existing)   # repetição do mesmo pedido: devolve o resultado, não executa de novo
        with self._lock:
            preview = self._previews.get(preview_id)
        if preview is None or preview.expires <= self._clock() or preview.user_id != user.id:
            raise ActionError(404, "preview_not_found", "Pré-visualização inexistente ou expirada. Refaça o pedido.")
        action = self._require_enabled(preview.action_id)   # o kill switch vale também entre preview e execução
        since = datetime.now(timezone.utc) - timedelta(seconds=AUTH_WINDOW_SECONDS)
        failures = db.execute(select(func.count()).select_from(AuditEvent).where(
            AuditEvent.actor_id == user.id, AuditEvent.resource_type == "action", AuditEvent.result == AuditResult.denied,
            AuditEvent.created_at >= since)).scalar_one()
        if failures >= AUTH_FAILURE_LIMIT:
            raise ActionError(429, "rate_limited", "Muitas tentativas negadas. Aguarde alguns minutos.")
        if not verify_password(password, user.password_hash):
            raise self._deny(db, user, action.id, 403, "reauth_failed", "Senha incorreta.")
        if action.tier == "T2" and (confirm_text or "") != preview.target.label:
            raise self._deny(db, user, action.id, 400, "confirmation_mismatch", "Digite exatamente o nome do alvo para confirmar.")
        target = preview.target
        remaining = self._cooldown_remaining(db, action, target)
        if remaining:
            raise ActionError(429, "cooldown", f"Aguarde {remaining} s antes de repetir esta ação neste alvo.")
        if self._hourly_count(db, action) >= action.hourly_limit:
            raise ActionError(429, "hourly_limit", "Limite por hora desta ação atingido.")
        lock_key = f"{action.id}:{target.id}"
        with self._lock:
            if lock_key in self._busy:
                raise ActionError(409, "busy", "Já há uma execução em andamento neste alvo.")
            self._busy.add(lock_key)
            self._previews.pop(preview_id, None)   # uso único
        try:
            return self._run(db, user, action, target, idempotency_key)
        finally:
            with self._lock:
                self._busy.discard(lock_key)

    def _run(self, db: Session, user: User, action: ActionDef, target: Target, key: str) -> dict:
        read, act = self._entries(action.integration)
        if act is None:   # sem credencial de ação: nada é registrado como execução, nada sai
            raise ActionError(409, "action_credential_missing", "Nenhuma chave de AÇÃO está configurada para este equipamento (Central de Comando).")
        row = ActionExecution(actor_id=user.id, action_id=action.id, target_id=target.id, target_label=target.label[:160],
                              status="executing", idempotency_key=key, trace_id=trace_id_var.get())
        db.add(row)
        db.commit()
        try:
            detail = self._send(action, target, act)
        except ActionError as error:
            return self._finish(db, user, row, "failed", error.message)
        except IntegrationError as error:
            return self._finish(db, user, row, "failed", {"credential_rejected": "Chave de ação recusada pelo equipamento.",
                                                         "identity_changed": "A identidade do equipamento mudou; nada foi enviado.",
                                                         "unreachable": "Equipamento inalcançável.",
                                                         "unsupported_version": "O equipamento não suporta esta ação."}.get(error.state, "O equipamento recusou o pedido."))
        row = self._finish(db, user, row, "sent", detail, raw=True)
        if action.verified:
            if self._background:
                threading.Thread(target=self._verify_bg, args=(row.id, action, target), daemon=True).start()
            else:
                self._verify_bg(row.id, action, target, session=db)
                db.refresh(row)
        return self._view(row)

    def _finish(self, db: Session, user: User, row: ActionExecution, status: str, detail: str, raw: bool = False):
        row.status, row.detail = status, detail[:240]
        if status in ("failed", "verified", "unverified") or not CATALOG[row.action_id].verified:
            row.finished_at = datetime.now(timezone.utc)
        db.commit()
        self._audit(db, user, row.id, AuditResult.error if status == "failed" else AuditResult.success)
        return row if raw else self._view(row)

    # ---------- envio (único ponto que escreve) ----------
    def _send(self, action: ActionDef, target: Target, act: Entry) -> str:
        c = target.context
        if action.id == "unifi.device.restart":
            path = f"{c['base']}/v1/sites/{c['site_id']}/devices/{c['device_id']}/actions"
            self._writer(act, path, {"action": "RESTART"}).post_json(path, {"action": "RESTART"})
            return "Pedido de reinício aceito pelo UniFi."
        if action.id == "unifi.port.powercycle":
            path = f"{c['base']}/v1/sites/{c['site_id']}/devices/{c['device_id']}/interfaces/ports/{c['port']}/actions"
            self._writer(act, path, {"action": "POWER_CYCLE"}).post_json(path, {"action": "POWER_CYCLE"})
            return "Ciclo de energia da porta aceito pelo UniFi."
        if action.id == "pfsense.service.restart":
            body = {"name": c["service"], "action": "restart"}
            self._writer(act, "/api/v2/status/service", body).post_json("/api/v2/status/service", body)
            return f"Reinício do serviço {c['service']} solicitado ao pfSense."
        if action.id == "pfsense.wol.send":
            body = {"interface": c["interface"], "mac_addr": c["mac"]}
            self._writer(act, "/api/v2/services/wake_on_lan/send", body).post_json("/api/v2/services/wake_on_lan/send", body)
            return "Pacote Wake-on-LAN enviado pelo pfSense."
        self._writer(act, "/api/v2/diagnostics/reboot", {}).post_json("/api/v2/diagnostics/reboot", {})
        return "Reinício do pfSense solicitado."

    # ---------- verificação posterior ----------
    def _verify_bg(self, execution_id: str, action: ActionDef, target: Target, session: Session | None = None) -> None:
        own = session is None
        db = session or self._factory()
        try:
            status, detail = self._verify(action, target)
            row = db.get(ActionExecution, execution_id)
            if row is not None:
                row.status, row.detail, row.finished_at = status, detail[:240], datetime.now(timezone.utc)
                db.commit()
        except Exception:   # noqa: BLE001 — a verificação nunca derruba o Core
            db.rollback()
        finally:
            if own:
                db.close()

    def _poll(self, check: Callable[[], bool], seconds: float, every: float = 5.0) -> bool:
        deadline = self._clock() + seconds
        while self._clock() < deadline:
            try:
                if check():
                    return True
            except IntegrationError:
                pass
            self._sleep(every)
        return False

    def _verify(self, action: ActionDef, target: Target) -> tuple[str, str]:
        c = target.context
        if action.id == "unifi.device.restart":
            adapter, site_id, _ = self._unifi()
            before = c.get("uptime_before")

            def back() -> bool:
                device = adapter.find_device(site_id, c["device_id"])
                up = device and device["uptime_seconds"]
                return bool(device and device["state"] == "online" and up is not None and (before is None or up < before))

            ok = self._poll(back, 180)
            return ("verified", "O dispositivo voltou (uptime reiniciado).") if ok else ("unverified", "Não foi possível confirmar a volta do dispositivo no tempo esperado.")
        if action.id == "pfsense.service.restart":
            adapter, _ = self._pfsense()
            ok = self._poll(lambda: any(s["name"] == c["service"] and s["running"] is True for s in adapter.services()), 30, 3)
            return ("verified", "O serviço está em execução.") if ok else ("unverified", "Não foi possível confirmar que o serviço voltou a executar.")
        adapter, _ = self._pfsense()
        went_down = {"seen": False}

        def back() -> bool:
            try:
                adapter.detect()
            except IntegrationError:
                went_down["seen"] = True
                return False
            return went_down["seen"]

        ok = self._poll(back, 600, 10)
        return ("verified", "O pfSense reiniciou e voltou a responder.") if ok else ("unverified", "Não foi possível confirmar a volta do pfSense no tempo esperado.")

    # ---------- consultas ----------
    def executions(self, db: Session, limit: int = 30) -> list[dict]:
        rows = db.execute(select(ActionExecution).order_by(ActionExecution.created_at.desc()).limit(limit)).scalars().all()
        return [self._view(r) for r in rows]

    def execution(self, db: Session, execution_id: str) -> dict | None:
        row = db.get(ActionExecution, execution_id)
        return self._view(row) if row else None
