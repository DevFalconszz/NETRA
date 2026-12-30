"""``netra diagnostico``: verifica a instalação e diz, em linguagem simples, o que está bem, o que merece atenção e o que fazer.

Só lê (arquivos da instalação e a API local da Central); não altera nada nem acessa a internet.
"""

import os
import shutil
import time
from datetime import datetime, timezone

from app import tls_setup
from app.tui.client import CentralClient

OK, WARN, BAD = "ok", "warn", "bad"
MIN_FREE_MB = 500
CERT_WARN_DAYS = 30
BACKUP_WARN_DAYS = 14


def _row(level: str, name: str, detail: str, hint: str | None = None) -> dict:
    return {"level": level, "name": name, "detail": detail, **({"hint": hint} if hint else {})}


def _permissions(layout) -> list[dict]:
    if os.name != "posix":
        return [_row(OK, "Permissões", "verificação de permissões só se aplica ao Linux")]
    problems = []
    for path in (layout.home, layout.integrations):
        if path.exists() and path.stat().st_mode & 0o077:
            problems.append(f"{path.name or path} acessível a outros usuários")
    key = layout.integrations / "vault.key"
    if key.exists() and key.stat().st_mode & 0o077:
        problems.append("vault.key acessível a outros usuários")
    tls_key = layout.tls / tls_setup.KEY_NAME
    if tls_key.exists() and tls_key.stat().st_mode & 0o077:
        problems.append("chave TLS do Core acessível a outros usuários")
    if problems:
        return [_row(BAD, "Permissões", "; ".join(problems), "Corrija com chmod 700 nas pastas e chmod 600 nas chaves.")]
    return [_row(OK, "Permissões", "pastas e chaves privadas (somente o seu usuário)")]


def _certificate(layout) -> dict:
    cert = layout.tls / tls_setup.CERT_NAME
    if not cert.exists():
        return _row(WARN, "Certificado do Core", "ainda não existe", "Rode `netra configurar` no primeiro uso.")
    try:
        from cryptography import x509

        expires = x509.load_pem_x509_certificate(cert.read_bytes()).not_valid_after_utc
    except Exception:   # noqa: BLE001 — arquivo ilegível vira aviso claro
        return _row(BAD, "Certificado do Core", "não foi possível ler o arquivo", "Restaure o certificado de um backup.")
    days = (expires - datetime.now(timezone.utc)).days
    when = expires.strftime("%d/%m/%Y")
    if days < 0:
        return _row(BAD, "Certificado do Core", f"vencido em {when}", "Renove com `python -m app.tls_setup --renew` (a impressão digital permanece).")
    if days < CERT_WARN_DAYS:
        return _row(WARN, "Certificado do Core", f"vence em {days} dias ({when})", "Renove antes de vencer (a impressão digital permanece).")
    return _row(OK, "Certificado do Core", f"válido até {when}")


def _disk(layout) -> dict:
    free_mb = shutil.disk_usage(layout.home if layout.home.exists() else layout.home.parent).free // (1024 * 1024)
    if free_mb < MIN_FREE_MB:
        return _row(BAD if free_mb < 100 else WARN, "Espaço em disco", f"{free_mb} MB livres", "Libere espaço: o banco e os backups crescem com o uso.")
    return _row(OK, "Espaço em disco", f"{free_mb} MB livres")


def _backups(layout) -> dict:
    files = sorted(layout.backups.glob("*.nbk"), key=lambda f: f.stat().st_mtime, reverse=True) if layout.backups.exists() else []
    if not files:
        return _row(WARN, "Backup", "nenhum backup cifrado criado", "Crie um com `netra backup criar` (guarde a senha: não é recuperável).")
    age = int((time.time() - files[0].stat().st_mtime) / 86400)
    if age > BACKUP_WARN_DAYS:
        return _row(WARN, "Backup", f"o mais recente tem {age} dias", "Crie um novo com `netra backup criar`.")
    return _row(OK, "Backup", f"mais recente há {age} dia(s)")


def collect(client: CentralClient) -> list[dict]:
    layout = client.layout
    rows = [_permissions(layout)[0], _certificate(layout), _disk(layout), _backups(layout)]
    state = client.call("GET", "/api/state")
    rows.insert(0, _row(OK, "Central", f"em execução (versão {state['version']})"))
    if not state["setup"]["initialized"]:
        rows.append(_row(WARN, "Configuração inicial", "pendente", "Rode `netra configurar`."))
    else:
        core = state["core"]
        if core["healthy"]:
            rows.append(_row(OK, "Core", f"em execução e saudável (porta {core['port']})"))
        elif core["running"]:
            rows.append(_row(WARN, "Core", "em execução, mas sem responder", "Veja `netra logs` e tente `netra core reiniciar`."))
        else:
            rows.append(_row(BAD, "Core", "parado: o celular não consegue conectar", "Inicie com `netra core iniciar`."))
    for item in client.call("GET", "/api/integrations")["data"]:
        label = f"Integração {item['name']}"
        if item["state"] == "connected":
            rows.append(_row(OK, label, f"conectada ({item.get('version') or 'versão não informada'})"))
        elif item["state"] == "not_configured":
            rows.append(_row(WARN, label, "não configurada", f"Conecte com `netra integracao conectar {item['name']} --url https://ENDERECO`."))
        else:
            rows.append(_row(BAD, label, item.get("state_text", item["state"]), "Rode `netra integracao testar` e confira credencial e certificado."))
    mode = client.call("GET", "/api/mode")
    if mode["mode"] == "interactive":
        rows.append(_row(WARN, "Modo de operação", f"INTERAÇÃO ({len(mode['enabled'])} ações habilitadas)", "Volte ao padrão com `netra modo leitura` se não precisa mais."))
    else:
        rows.append(_row(OK, "Modo de operação", "somente leitura (padrão)"))
    update = client.call("GET", "/api/update")
    if update.get("error") and not update.get("latest"):
        rows.append(_row(WARN, "Atualizações", f"não foi possível verificar ({update['error']})", "Normal sem internet; tente `netra atualizar verificar` depois."))
    elif update.get("available"):
        rows.append(_row(WARN, "Atualizações", f"versão {update['latest']['version']} disponível", "Instale com `netra atualizar instalar`."))
    else:
        rows.append(_row(OK, "Atualizações", "sem versão nova conhecida"))
    return rows


def summary(rows: list[dict]) -> dict:
    counts = {level: sum(1 for r in rows if r["level"] == level) for level in (OK, WARN, BAD)}
    return {"checks": rows, "ok": counts[OK], "warnings": counts[WARN], "problems": counts[BAD], "healthy": counts[BAD] == 0}


__all__ = ["collect", "summary"]
