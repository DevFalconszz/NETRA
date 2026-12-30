"""Comandos do ``netra``, categorizados. Cada comando devolve dados (para ``--json``) e uma função desenha o texto."""

import argparse
import getpass
import os
import sys
import time
import webbrowser
from collections.abc import Callable

from app.integrations import registry
from app.integrations.http import normalize_pin
from app.tui import diagnostics
from app.tui.ansi import Ui
from app.tui.client import CentralClient, CliError
from app.version import VERSION

STATE_TEXT = {"connected": "conectado", "not_configured": "não configurado", "credential_rejected": "credencial recusada",
              "identity_changed": "identidade mudou", "unsupported_version": "versão não suportada", "unreachable": "inalcançável",
              "bad_response": "resposta inesperada", "vault_error": "cofre indisponível"}
LEVEL = {"connected": "ok", "not_configured": "grey"}


def _level(state: str) -> str:
    return LEVEL.get(state, "bad")


def _seconds(value) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    days, rest = divmod(int(value), 86400)
    hours, rest = divmod(rest, 3600)
    return f"{days}d {hours}h" if days else f"{hours}h {rest // 60}min"


def _ask_secret(prompt: str, env: str | None) -> str:
    value = os.environ.get(env, "") if env else getpass.getpass(prompt)
    if not value:
        raise CliError("Segredo vazio.")
    return value


# ---------- dados ----------
def data_status(c: CentralClient, a) -> dict:
    state = c.call("GET", "/api/state")
    return {"version": VERSION, "state": state, "integrations": c.call("GET", "/api/integrations")["data"],
            "mode": c.call("GET", "/api/mode"), "update": c.call("GET", "/api/update")}


def data_core(c, a) -> dict:
    if a.acao == "status":
        return c.call("GET", "/api/state")["core"]
    return c.call("POST", f"/api/core/{ {'iniciar': 'start', 'parar': 'stop', 'reiniciar': 'restart'}[a.acao] }")


def data_configurar(c, a) -> dict:
    if c.call("GET", "/api/state")["setup"]["initialized"]:
        raise CliError("Esta instalação já foi configurada.")
    user = a.usuario or input("Usuário administrador: ").strip()
    password = _ask_secret("Senha (mínimo 12 caracteres): ", a.senha_env)
    if not a.senha_env and getpass.getpass("Confirme a senha: ") != password:
        raise CliError("As senhas não conferem.")
    return c.call("POST", "/api/setup", {"username": user, "password": password})


def data_integracao(c, a) -> dict:
    kinds = [a.tipo] if getattr(a, "tipo", None) else list(registry.kinds())
    if a.acao == "listar":
        return c.call("GET", "/api/integrations")
    if a.acao == "testar":
        out = {}
        for kind in kinds:
            try:
                out[kind] = {"ok": True, **c.call("POST", f"/api/integrations/{kind}/test")}
            except CliError as error:
                out[kind] = {"ok": False, "error": str(error)}
        return out
    if a.acao == "relatorio":
        return c.call("POST", f"/api/integrations/{a.tipo}/report")
    if a.acao == "remover":
        if not a.sim and input(f"Remover a credencial guardada de {a.tipo}? [s/N] ").strip().lower() not in ("s", "sim"):
            return {"removed": False, "cancelled": True}
        return c.call("DELETE", f"/api/integrations/{a.tipo}")
    if a.acao == "chave-acao":
        secret = _ask_secret("Chave de AÇÃO (não aparece): ", a.segredo_env)
        return c.call("POST", f"/api/integrations/{a.tipo}/action-key", {"secret": secret})
    # conectar
    shown = c.call("POST", "/api/integrations/probe", {"url": a.url})["fingerprint"]
    print(f"Identidade (SHA-256 da chave pública) apresentada por {a.url}:\n  {shown}", file=sys.stderr)
    if a.pin:
        if normalize_pin(a.pin) != shown:
            raise CliError("A impressão digital informada não confere com a do equipamento. Nada foi enviado.")
    elif input("Confira no próprio equipamento. Digite 'sim' se for exatamente igual: ").strip().lower() != "sim":
        raise CliError("Cancelado: nada foi salvo.")
    secret = _ask_secret("Chave de API ou senha da conta local (não aparece): ", a.segredo_env)
    body = {"url": a.url, "fingerprint": shown, "secret": secret, "site": a.site}
    if a.usuario:
        body["username"] = a.usuario
    return c.call("POST", f"/api/integrations/{a.tipo}/connect", body)


def data_rede(c, a) -> dict:
    return c.call("GET", "/api/network")


def data_modo(c, a) -> dict:
    if a.acao == "ver":
        return c.call("GET", "/api/mode")
    if a.acao == "leitura":
        return c.call("POST", "/api/mode/read-only")
    if not a.confirmo:
        raise CliError("O modo de interação permite alterar equipamentos. Repita com --confirmo para ativá-lo.")
    return c.call("POST", "/api/mode", {"mode": "interactive", "enabled": a.acao_id or [], "acknowledge": True})


def data_historico(c, a) -> dict:
    return c.call("GET", "/api/actions/history")


def data_atualizar(c, a) -> dict:
    if a.acao == "estado":
        return c.call("GET", "/api/update")
    if a.acao == "verificar":
        return c.call("POST", "/api/update/check")
    if a.acao in ("auto-ligar", "auto-desligar"):
        return c.call("POST", "/api/update/settings", {"enabled": a.acao == "auto-ligar"})
    status = c.call("POST", "/api/update/check")
    if not status["available"]:
        return status
    if not a.sim and input(f"Instalar a versão {status['latest']['version']} agora? [s/N] ").strip().lower() not in ("s", "sim"):
        return {**status, "cancelled": True}
    c.call("POST", "/api/update/install")
    while True:
        time.sleep(1)
        try:
            status = c.call("GET", "/api/update")
        except CliError:
            return {"phase": "restarting", "message": "A Central reiniciou para concluir a atualização."}
        if status["phase"] in ("restarting", "error", "idle"):
            return status


def data_backup(c, a) -> dict:
    if a.acao == "listar":
        return c.call("GET", "/api/backups")
    password = _ask_secret("Senha do backup (mínimo 12; não é recuperável): ", a.senha_env)
    return c.call("POST", "/api/backup", {"passphrase": password, "include_tls": not a.sem_tls})


def data_logs(c, a) -> dict:
    return c.call("GET", f"/api/logs?lines={a.linhas}")


def data_encerrar(c, a) -> dict:
    c.ensure_running()
    return c.call("POST", "/api/central/stop")


def data_diagnostico(c, a) -> dict:
    return diagnostics.summary(diagnostics.collect(c))


def data_completar(c, a) -> dict:
    from app.tui.completion import generate

    return {"shell": a.shell, "script": generate(a.shell)}


def data_painel(c, a) -> dict:
    url = c.panel_url()
    if not a.sem_abrir:
        webbrowser.open(url)
    return {"url": url}


# ---------- texto ----------
def text_status(ui: Ui, d: dict) -> list[str]:
    s, core = d["state"], d["state"]["core"]
    lines = [f"{ui.paint('NETRA', 'bold', 'acc')} {d['version']}   {s['os']}",
             f"{ui.dot('ok' if core['healthy'] else 'bad' if core['running'] else 'warn')} Core: "
             + (f"em execução (porta {core['port']})" if core["running"] else "parado"),
             f"{ui.dot('ok' if s['setup']['initialized'] else 'warn')} Configuração inicial: " + ("concluída" if s["setup"]["initialized"] else "pendente")]
    for row in d["integrations"]:
        lines.append(f"{ui.dot(_level(row['state']))} {row['name'].upper():8} {STATE_TEXT.get(row['state'], row['state'])}" + (f" · {row['version']}" if row.get("version") else ""))
    mode = d["mode"]
    lines.append(f"{ui.dot('warn' if mode['mode'] == 'interactive' else 'ok')} Modo: " + ("INTERAÇÃO (" + str(len(mode['enabled'])) + " ações)" if mode["mode"] == "interactive" else "somente leitura"))
    u = d["update"]
    lines.append(f"{ui.dot('warn' if u['available'] else 'ok')} " + (f"Atualização disponível: {u['latest']['version']}" if u["available"] else "Sem atualização pendente"))
    return lines


def text_core(ui, d):
    return [f"{ui.dot('ok' if d.get('healthy') else 'bad')} Core: " + ("em execução" if d.get("running") else "parado") + (f" (porta {d['port']})" if d.get("port") else "")]


def text_integracao(ui, d):
    if "data" in d:
        return [f"{ui.dot(_level(r['state']))} {r['name'].upper():8} {STATE_TEXT.get(r['state'], r['state'])}" + (f" · {r['version']}" if r.get("version") else "") for r in d["data"]]
    if "endpoints" in d:
        return [f"{r['path']}: {r['result']}" for r in d["endpoints"]] + [d.get("note", "")]
    if "notes" in d:
        return [f"{ui.dot('ok')} Conectado · versão {d.get('version') or '—'}", *("  " + n for n in d["notes"])]
    if "removed" in d:
        return ["Credencial removida." if d["removed"] else "Nada foi removido."]
    if all(isinstance(v, dict) for v in d.values()) and d:
        return [f"{ui.dot('ok' if v.get('ok') else 'bad')} {k.upper():8} " + (f"ok · {v.get('version') or '—'}" if v.get("ok") else v.get("error", "falhou")) for k, v in d.items()]
    return ["Concluído."]


def text_rede(ui, d):
    lines = [ui.rule("Link / WAN")]
    link = d["link"]
    lines.append(f"{ui.dot({'ok': 'ok', 'degraded': 'warn'}.get(link['overall'], 'bad'))} Estado: {link['overall']}" if link["state"] == "connected" else "pfSense não conectado.")
    for g in link.get("gateways", []):
        lines.append(f"   {g['name']:22} {g['status']:9} latência {g.get('latency_ms') if g.get('latency_ms') is not None else '—'} ms · perda {g.get('loss_percent') if g.get('loss_percent') is not None else '—'}%")
    pf = d["pfsense"]
    if pf["state"] == "connected":
        sysd = pf["data"]["system"]
        lines += [ui.rule("pfSense " + (pf["version"] or "")),
                  f"   CPU {sysd.get('cpu_percent')}% · memória {sysd.get('memory_percent')}% · disco {sysd.get('disk_percent')}% · ativo há {_seconds(sysd.get('uptime_seconds'))}"]
    un = d["unifi"]
    if un["state"] == "connected":
        x = un["data"]
        lines += [ui.rule("UniFi " + (un["version"] or "")),
                  f"   {x['clients']['total']} clientes ({x['clients']['wired']} com fio, {x['clients']['wireless']} sem fio) · {x['devices_total']} dispositivos"]
        lines += [f"   {ui.dot('ok' if dev['state'] == 'online' else 'bad')} {dev['name']:24} {dev['state']}" for dev in x["devices"][:30]]
    return lines


def text_modo(ui, d):
    lines = [f"{ui.dot('warn' if d['mode'] == 'interactive' else 'ok')} Modo atual: " + ("INTERAÇÃO" if d["mode"] == "interactive" else "somente leitura")]
    for a in d.get("actions", []):
        mark = "[x]" if a["enabled"] else "[ ]"
        lines.append(f"  {mark} {a['id']:28} {a['tier']}  {a['title']}" + (ui.paint("  (não validada)", "warn") if a["unvalidated"] else ""))
    lines.append("  Chaves de ação: " + ", ".join(f"{k}={'sim' if v else 'não'}" for k, v in d.get("credentials", {}).items()))
    return lines


def text_historico(ui, d):
    return [f"{r['created_at'] or '—'}  {r['status']:10} {r['title']} → {r['target_label']}" for r in d["data"]] or ["Nenhuma ação executada."]


def text_atualizar(ui, d):
    if d.get("cancelled"):
        return ["Cancelado."]
    if d.get("phase") in ("restarting", "error") and d.get("message"):
        return [d["message"]]
    lines = [f"Instalada: {d['current']}" + ("  ·  verificação automática " + ("ligada" if d.get("enabled") else "desligada") if "enabled" in d else "")]
    lines.append(f"{ui.dot('warn')} Versão nova disponível: {d['latest']['version']}" if d.get("available") else f"{ui.dot('ok')} Você está na versão mais recente.")
    if d.get("error"):
        lines.append(f"{ui.dot('bad')} Não foi possível verificar agora ({d['error']}); o resultado acima pode estar desatualizado.")
    return lines


def text_backup(ui, d):
    if "data" in d:
        return [f"{f['name']}  {f['size'] // 1024} KB" for f in d["data"]] + [f"Pasta: {d['folder']}"]
    return [f"Backup criado: {d['file']}", "Guarde a senha: ela não é recuperável."]


def text_logs(ui, d):
    return d["lines"] or ["(sem registros)"]


def text_encerrar(ui, d):
    return [f"{ui.dot('warn')} Central e Core encerrados."] if d.get("stopping") else ["Nada a encerrar."]


def text_diagnostico(ui, d):
    lines = []
    for row in d["checks"]:
        lines.append(f"{ui.dot(row['level'])} {row['name']:<24} {row['detail']}")
        if row.get("hint"):
            lines.append(ui.paint("    → " + row["hint"], "grey"))
    verdict = "Tudo certo." if d["healthy"] and not d["warnings"] else ("Funcionando, com avisos." if d["healthy"] else "Há problemas a resolver.")
    lines.append("")
    lines.append(f"{verdict} {d['ok']} ok · {d['warnings']} aviso(s) · {d['problems']} problema(s)")
    return lines


def text_completar(ui, d):
    return d["script"].rstrip("\n").split("\n")


def text_painel(ui, d):
    return ["Painel web: " + d["url"], "(o link contém um acesso temporário; não o compartilhe)"]


def text_configurar(ui, d):
    return [f"{ui.dot('ok')} NETRA configurado. Impressão digital do Core:", "  " + d["fingerprint"]]


# ---------- tabela e parser ----------
COMMANDS: dict[str, tuple[Callable, Callable]] = {
    "status": (data_status, text_status), "core": (data_core, text_core), "configurar": (data_configurar, text_configurar),
    "integracao": (data_integracao, text_integracao), "rede": (data_rede, text_rede), "modo": (data_modo, text_modo),
    "historico": (data_historico, text_historico), "atualizar": (data_atualizar, text_atualizar), "backup": (data_backup, text_backup),
    "logs": (data_logs, text_logs), "painel": (data_painel, text_painel), "encerrar": (data_encerrar, text_encerrar), "diagnostico": (data_diagnostico, text_diagnostico), "completar": (data_completar, text_completar),
}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="netra", description="NETRA no terminal. Sem comando, abre o menu.",
                                epilog="Categorias: status · core · integracao · rede · modo · historico · atualizar · backup · logs · painel · diagnostico · completar · encerrar · configurar · menu")
    p.add_argument("--json", action="store_true", help="Saída em JSON (para scripts).")
    p.add_argument("--sem-cor", action="store_true", help="Sem cores nem molduras Unicode.")
    p.add_argument("--versao", action="version", version=f"NETRA {VERSION}")
    sub = p.add_subparsers(dest="comando")
    sub.add_parser("menu", help="Menu ASCII interativo com atalhos de teclado.")
    sub.add_parser("status", help="Resumo: Core, integrações, modo e atualização.")
    c = sub.add_parser("core", help="Controla o Core (servidor que o celular usa).")
    c.add_argument("acao", choices=["status", "iniciar", "parar", "reiniciar"])
    cf = sub.add_parser("configurar", help="Primeiro uso: cria o banco, o certificado e o administrador.")
    cf.add_argument("--usuario")
    cf.add_argument("--senha-env", help="Lê a senha desta variável de ambiente.")
    i = sub.add_parser("integracao", help="pfSense e UniFi: listar, conectar, testar, relatório, remover.")
    i.add_argument("acao", choices=["listar", "conectar", "testar", "relatorio", "remover", "chave-acao"])
    i.add_argument("tipo", nargs="?", choices=list(registry.kinds()))
    i.add_argument("--url")
    i.add_argument("--usuario", help="UniFi sem chave de API: conta LOCAL somente leitura.")
    i.add_argument("--pin", help="Impressão digital conferida no equipamento (evita a pergunta).")
    i.add_argument("--site")
    i.add_argument("--segredo-env", help="Lê o segredo desta variável de ambiente.")
    i.add_argument("--sim", action="store_true", help="Não pergunta antes de remover.")
    sub.add_parser("rede", help="Link/WAN, pfSense e UniFi ao vivo.")
    m = sub.add_parser("modo", help="Modo de operação: somente leitura (padrão) ou interação.")
    m.add_argument("acao", choices=["ver", "leitura", "interacao"])
    m.add_argument("--acao-id", action="append", help="ID da ação a habilitar (repita).")
    m.add_argument("--confirmo", action="store_true", help="Confirma que entende que o modo de interação altera equipamentos.")
    sub.add_parser("historico", help="Últimas ações executadas em equipamentos.")
    u = sub.add_parser("atualizar", help="Atualizações do NETRA pelo GitHub oficial.")
    u.add_argument("acao", choices=["estado", "verificar", "instalar", "auto-ligar", "auto-desligar"], nargs="?", default="estado")
    u.add_argument("--sim", action="store_true", help="Instala sem perguntar.")
    b = sub.add_parser("backup", help="Cópia de segurança cifrada.")
    b.add_argument("acao", choices=["criar", "listar"])
    b.add_argument("--senha-env")
    b.add_argument("--sem-tls", action="store_true", help="Não inclui a identidade (certificado) do Core.")
    lg = sub.add_parser("logs", help="Registro do Core.")
    lg.add_argument("--linhas", type=int, default=50)
    sub.add_parser("diagnostico", help="Verifica a instalação: Core, certificado, permissões, disco, backup e integrações.")
    cp = sub.add_parser("completar", help="Gera o autocompletar para bash ou zsh (veja docs/operations/CENTRAL.md).")
    cp.add_argument("shell", choices=["bash", "zsh"])
    sub.add_parser("encerrar", help="Encerra a Central em segundo plano (e o Core que ela mantém).")
    pn = sub.add_parser("painel", help="Abre o painel web (visual).")
    pn.add_argument("--sem-abrir", action="store_true", help="Só mostra o link.")
    return p
