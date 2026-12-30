"""Servidor da Central de Comando.

Segurança (tudo testado):
- escuta **somente** em 127.0.0.1; pedidos com ``Host`` diferente são recusados (contra DNS rebinding);
- acesso por token aleatório por execução, trocado por cookie ``HttpOnly; SameSite=Strict``;
- escritas exigem o cabeçalho ``X-Netra-Console`` (força *preflight* CORS) e ``Origin`` do próprio console;
- CSP restritiva, sem recursos externos; credenciais digitadas nunca são registradas nem devolvidas.
"""

import hmac
import logging
import socket
import threading
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import Body, Depends, FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import backup, migrate, tls_setup
from app.actions.catalog import CATALOG
from app.actions.mode import INTERACTIVE, READ_ONLY, ModeStore
from app.console.supervisor import CoreSupervisor, lan_addresses
from app.integrations import registry
from app.integrations.cli import STATE_TEXT
from app.integrations.connect import check, compatibility_report, connect
from app.integrations.errors import IntegrationError
from app.integrations.http import probe_fingerprint
from app.integrations.service import IntegrationService
from app.integrations.vault import CredentialVault, VaultError
from app.models import ActionExecution, InstallationSetup
from app.paths import Layout, os_label, resource_dir
from app.setup import run_setup
from app.updater import UpdateError, Updater
from app.version import VERSION

COOKIE = "netra_console"
STATIC = resource_dir() / "app" / "console" / "static"
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


class SetupBody(BaseModel):
    username: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=12, max_length=256)
    names: list[str] = Field(default_factory=list, max_length=10)


class ProbeBody(BaseModel):
    url: str = Field(min_length=8, max_length=300)


class ConnectBody(BaseModel):
    url: str = Field(min_length=8, max_length=300)
    fingerprint: str = Field(min_length=64, max_length=95)
    secret: str = Field(min_length=1, max_length=512)
    site: str | None = Field(default=None, max_length=120)
    username: str | None = Field(default=None, max_length=120)   # UniFi: conta local somente leitura (sem chave de API)


class ModeBody(BaseModel):
    mode: Literal["read_only", "interactive"]
    enabled: list[str] = Field(default_factory=list, max_length=20)
    acknowledge: bool = False


class ActionKeyBody(BaseModel):
    secret: str = Field(min_length=1, max_length=512)


class UpdateSettingsBody(BaseModel):
    enabled: bool


class BackupBody(BaseModel):
    passphrase: str = Field(min_length=12, max_length=256)
    include_tls: bool = True


def _unknown_kind(kind: str, needs_actions: bool = False) -> JSONResponse | None:
    spec = registry.get(kind)
    if spec is None:
        return _error("Tipo de integração desconhecido.", 404)
    if needs_actions and not spec.actions:
        return _error(f"{spec.label} não tem ações no catálogo.", 409)
    return None


def _error(message: str, status: int = 400) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status)


_PUBLIC_ERRORS = (ValueError, VaultError, backup.BackupError, IntegrationError)   # mensagens escritas pelo NETRA, em português


def _problem(error: Exception, status: int = 400) -> JSONResponse:
    """Só exceções de validação do próprio NETRA mostram o texto; qualquer outra vira mensagem genérica (sem caminhos ou
    detalhes internos). O tipo fica no registro do Core."""
    if isinstance(error, _PUBLIC_ERRORS) and error.args and isinstance(error.args[0], str):
        return _error(error.args[0][:300], status)
    logging.getLogger("netra.console").warning("falha em operação da Central: %s", type(error).__name__)
    return _error("Não foi possível concluir a operação. Veja os registros do Core.", status)


def create_console_app(layout: Layout, token: str, supervisor: CoreSupervisor, engine: Engine, updater: Updater | None = None,
                       stop: Callable[[], None] | None = None) -> FastAPI:
    app = FastAPI(title="NETRA Central de Comando", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.port = 0
    updates = updater or Updater(layout)
    vault = CredentialVault(layout.integrations)
    service = IntegrationService(vault, timeout=6.0, cache_seconds=5.0)

    def allowed_hosts() -> set[str]:
        return {f"127.0.0.1:{app.state.port}", f"localhost:{app.state.port}"}

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if request.headers.get("host", "") not in allowed_hosts():
            return PlainTextResponse("Host não permitido.", status_code=421)
        if request.method not in ("GET", "HEAD"):
            origin = request.headers.get("origin")
            if request.headers.get("x-netra-console") != "1" or (origin is not None and origin.split("://", 1)[-1] not in allowed_hosts()):
                return _error("Pedido recusado.", 403)
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = CSP
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    def authed(request: Request) -> None:
        if not hmac.compare_digest(request.cookies.get(COOKIE, ""), token):
            raise PermissionError

    @app.exception_handler(PermissionError)
    async def denied(request: Request, exc: PermissionError):
        return _error("Abra a Central pelo programa (o link contém o acesso).", 401)

    # ---------- páginas ----------
    @app.get("/api/ping")
    def ping():
        return {"app": "netra-central", "version": VERSION}

    @app.get("/")
    def index(request: Request, t: str | None = None):
        if t is not None:
            if not hmac.compare_digest(t, token):
                return PlainTextResponse("Acesso negado.", status_code=401)
            response = RedirectResponse("/", status_code=303)
            response.set_cookie(COOKIE, token, httponly=True, samesite="strict", path="/")
            return response
        if not hmac.compare_digest(request.cookies.get(COOKIE, ""), token):
            return PlainTextResponse("Abra a Central pelo programa NETRA Central (o link contém o acesso).", status_code=401)
        return FileResponse(STATIC / "index.html", media_type="text/html; charset=utf-8")

    @app.get("/static/{name}", dependencies=[Depends(authed)])
    def static(name: str):
        if name not in ("app.js", "app.css", "logo.png"):
            return PlainTextResponse("Não encontrado.", status_code=404)
        return FileResponse(STATIC / name)

    # ---------- estado ----------
    def admin_exists() -> bool | None:
        try:
            with Session(engine) as db:
                return db.get(InstallationSetup, 1) is not None
        except SQLAlchemyError:
            return None   # banco ainda sem migrações

    @app.get("/api/state", dependencies=[Depends(authed)])
    def state():
        initialized = admin_exists()
        cert = layout.tls / tls_setup.CERT_NAME
        fingerprint = tls_setup.fingerprint(tls_setup.show(layout.tls)) if cert.exists() else None
        addresses = lan_addresses()
        return {
            "version": VERSION, "os": os_label(), "home": str(layout.home),
            "setup": {"initialized": bool(initialized), "database_ready": initialized is not None, "tls_ready": cert.exists()},
            "core": {"running": supervisor.running, "pid": supervisor.pid, "port": supervisor.port, "healthy": supervisor.healthy()},
            "phone": {"addresses": [f"https://{a}:{supervisor.port}/api/v1" for a in addresses], "fingerprint": fingerprint},
            "now": datetime.now(timezone.utc).isoformat(),
        }

    @app.post("/api/setup", dependencies=[Depends(authed)])
    def setup(body: SetupBody):
        if admin_exists():
            return _error("Esta instalação já foi configurada.", 409)
        names: list[str] = []
        for candidate in [*body.names, *lan_addresses(), socket.gethostname(), "127.0.0.1", "localhost"]:
            try:
                tls_setup._san([candidate])
            except ValueError:
                continue
            if candidate not in names:
                names.append(candidate)
        try:
            report = run_setup(tls_dir=layout.tls, names=names[:20], database=engine, migrate=lambda: migrate.upgrade(layout.database_url),
                               ask_admin=lambda: (body.username.strip(), body.password))
        except (ValueError, OSError) as error:
            return _problem(error)
        return {"fingerprint": report.fingerprint, "admin_created": report.admin_created}

    # ---------- Core ----------
    @app.post("/api/core/{action}", dependencies=[Depends(authed)])
    def core(action: Literal["start", "stop", "restart"]):
        if action != "start":
            supervisor.stop()
        if action != "stop":
            if not (layout.tls / tls_setup.CERT_NAME).exists() or not admin_exists():
                return _error("Conclua a configuração inicial antes de iniciar o Core.", 409)
            try:
                supervisor.start()
            except RuntimeError as error:
                return _problem(error, 409)
            supervisor.wait_healthy(15)
        return {"running": supervisor.running, "healthy": supervisor.healthy()}

    @app.get("/api/logs", dependencies=[Depends(authed)])
    def logs(lines: int = 200):
        return {"lines": supervisor.tail(max(1, min(lines, 500)))}

    # ---------- integrações ----------
    @app.get("/api/integrations", dependencies=[Depends(authed)])
    def integrations():
        try:
            states = service.states()
            entries = {n: vault.get(n) for n in vault.names()}
        except VaultError:
            return _error("Cofre de credenciais indisponível ou adulterado.", 500)
        return {"data": [{**s, "state_text": STATE_TEXT.get(s["state"], s["state"]), "url_set": s["name"] in entries} for s in states]}

    @app.post("/api/integrations/probe", dependencies=[Depends(authed)])
    def probe(body: ProbeBody):
        try:
            return {"fingerprint": probe_fingerprint(body.url, 6.0)}
        except (IntegrationError, ValueError) as error:
            return _problem(error)

    @app.post("/api/integrations/{kind}/connect", dependencies=[Depends(authed)])
    def connect_integration(kind: str, body: ConnectBody):
        if (bad := _unknown_kind(kind)) is not None:
            return bad
        try:
            version, notes = connect(vault, kind, body.url, body.secret, confirmed_pin=body.fingerprint, site=body.site, username=body.username)
        except IntegrationError as error:
            return _error(f"{STATE_TEXT.get(error.state, error.state)}. Nada foi salvo.")
        except (ValueError, VaultError, OSError) as error:
            return _problem(error)
        service._cache.clear()   # noqa: SLF001 — reflete a nova credencial na hora
        return {"version": version, "notes": notes}

    @app.post("/api/integrations/{kind}/test", dependencies=[Depends(authed)])
    def test_integration(kind: str):
        if (bad := _unknown_kind(kind)) is not None:
            return bad
        try:
            entry = vault.get(kind)
            if entry is None:
                return _error("Não configurado.", 404)
            version, notes = check(kind, entry, 6.0)
        except IntegrationError as error:
            return _error(STATE_TEXT.get(error.state, error.state))
        except VaultError as error:
            return _problem(error, 500)
        return {"version": version, "notes": notes}

    @app.post("/api/integrations/{kind}/report", dependencies=[Depends(authed)])
    def report(kind: str):
        if (bad := _unknown_kind(kind)) is not None:
            return bad
        try:
            entry = vault.get(kind)
            if entry is None:
                return _error("Não configurado.", 404)
            return compatibility_report(entry, kind)
        except IntegrationError as error:
            return _error(STATE_TEXT.get(error.state, error.state))
        except VaultError as error:
            return _problem(error, 500)

    @app.delete("/api/integrations/{kind}", dependencies=[Depends(authed)])
    def remove(kind: str):
        if (bad := _unknown_kind(kind)) is not None:
            return bad
        try:
            removed = vault.delete(kind)
        except VaultError as error:
            return _problem(error, 500)
        service._cache.clear()   # noqa: SLF001
        return {"removed": removed}

    @app.get("/api/network", dependencies=[Depends(authed)])
    def network():
        link = service.link()
        pf, un = service.overview("pfsense"), service.overview("unifi")
        return {"link": link, "pfsense": {"state": pf["state"], "version": pf["version"], "data": pf["data"]},
                "unifi": {"state": un["state"], "version": un["version"], "data": un["data"]}}

    # ---------- modo de interação e ações ----------
    modes = ModeStore(layout.mode_file)

    def mode_view() -> dict:
        mode = modes.read()
        try:
            names = set(vault.names())
        except VaultError:
            names = set()
        return {"mode": mode.mode, "changed_at": mode.changed_at, "enabled": sorted(mode.enabled),
                "credentials": {k: f"{k}-actions" in names for k in registry.kinds() if registry.require(k).actions},
                "actions": [{"id": a.id, "integration": a.integration, "title": a.title, "tier": a.tier, "impact": a.impact,
                             "reversal": a.reversal, "unvalidated": a.unvalidated, "enabled": a.id in mode.enabled} for a in CATALOG.values()]}

    @app.get("/api/mode", dependencies=[Depends(authed)])
    def get_mode():
        return mode_view()

    @app.post("/api/mode", dependencies=[Depends(authed)])
    def set_mode(body: ModeBody):
        unknown = [a for a in body.enabled if a not in CATALOG]
        if unknown:
            return _error("Ação desconhecida: " + ", ".join(unknown))
        if body.mode == INTERACTIVE and not body.acknowledge:
            return _error("Confirme que entende que o modo de interação permite alterar equipamentos.", 400)
        modes.write(body.mode, body.enabled if body.mode == INTERACTIVE else [])
        return mode_view()

    @app.post("/api/mode/read-only", dependencies=[Depends(authed)])
    def panic():
        """Kill switch: vale na hora, sem reiniciar o Core."""
        modes.write(READ_ONLY, [])
        return mode_view()

    @app.post("/api/integrations/{kind}/action-key", dependencies=[Depends(authed)])
    def set_action_key(kind: str, body: ActionKeyBody):
        if (bad := _unknown_kind(kind, True)) is not None:
            return bad
        try:
            base = vault.get(kind)
            if base is None:
                return _error("Conecte a leitura deste equipamento primeiro (mesmo endereço e identidade).", 409)
            version, notes = connect(vault, kind, base.url, body.secret, confirmed_pin=base.pin or "", site=base.options.get("site"),
                                     name=f"{kind}-actions")
        except IntegrationError as error:
            return _error(f"{STATE_TEXT.get(error.state, error.state)}. Nada foi salvo.")
        except (ValueError, VaultError, OSError) as error:
            return _problem(error)
        return {"version": version, "configured": True}

    @app.delete("/api/integrations/{kind}/action-key", dependencies=[Depends(authed)])
    def delete_action_key(kind: str):
        if (bad := _unknown_kind(kind, True)) is not None:
            return bad
        try:
            return {"removed": vault.delete(f"{kind}-actions")}
        except VaultError as error:
            return _problem(error, 500)

    @app.get("/api/actions/history", dependencies=[Depends(authed)])
    def action_history():
        try:
            with Session(engine) as db:
                rows = db.execute(select(ActionExecution).order_by(ActionExecution.created_at.desc()).limit(30)).scalars().all()
                return {"data": [{"id": r.id, "action_id": r.action_id, "title": CATALOG[r.action_id].title if r.action_id in CATALOG else r.action_id,
                                  "target_label": r.target_label, "status": r.status, "detail": r.detail,
                                  "created_at": (r.created_at.isoformat() if r.created_at else None)} for r in rows]}
        except SQLAlchemyError:
            return {"data": []}

    @app.post("/api/central/stop", dependencies=[Depends(authed)])
    def stop_central():
        if stop is None:
            return _error("Encerramento remoto indisponível nesta execução.", 409)
        threading.Timer(0.4, stop).start()   # responde antes de sair; o Core também é parado ao encerrar
        return {"stopping": True}

    # ---------- atualização ----------
    def action_running() -> bool:
        try:
            with Session(engine) as db:
                since = datetime.now(timezone.utc) - timedelta(minutes=15)
                return db.execute(select(ActionExecution.id).where(ActionExecution.status == "executing", ActionExecution.created_at >= since)
                                  .limit(1)).first() is not None
        except SQLAlchemyError:
            return False

    @app.get("/api/update", dependencies=[Depends(authed)])
    def update_status():
        return updates.status()

    @app.post("/api/update/check", dependencies=[Depends(authed)])
    def update_check():
        return updates.check(force=True)

    @app.post("/api/update/install", dependencies=[Depends(authed)])
    def update_install():
        try:
            return updates.install(busy=action_running)
        except UpdateError as error:
            return _error(error.message, 409)

    @app.post("/api/update/settings", dependencies=[Depends(authed)])
    def update_settings(body: UpdateSettingsBody):
        updates.set_enabled(body.enabled)
        return updates.status()

    # ---------- backup ----------
    @app.post("/api/backup", dependencies=[Depends(authed)])
    def make_backup(body: BackupBody = Body(...)):
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        out = layout.backups / f"netra-{stamp}.nbk"
        try:
            info = backup.create(layout.database, out, tls_dir=layout.tls if body.include_tls else None, passphrase=body.passphrase)
        except (backup.BackupError, OSError) as error:
            return _problem(error)
        return {"file": str(out), "schema_revision": info.get("schema_revision")}

    @app.get("/api/backups", dependencies=[Depends(authed)])
    def backups():
        files = sorted(layout.backups.glob("*.nbk"), reverse=True)[:20]
        return {"data": [{"name": f.name, "size": f.stat().st_size} for f in files], "folder": str(layout.backups)}

    return app
