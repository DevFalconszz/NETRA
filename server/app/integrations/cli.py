"""Configuração das integrações **no computador do Core** (nunca pelo celular).

    python -m app.integrations add unifi  --url https://HOST:8443
    python -m app.integrations add pfsense --url https://HOST
    python -m app.integrations test [unifi|pfsense]
    python -m app.integrations report unifi|pfsense   (nomes de campos, sem valores)
    python -m app.integrations list | remove NAME

A credencial é pedida sem eco (ou lida de uma variável de ambiente) e guardada cifrada. A identidade do
equipamento (chave pública) é exibida e deve ser confirmada antes de qualquer credencial ser enviada.
"""

import argparse
import getpass
import os
import sys
from pathlib import Path

from app.integrations import registry
from app.integrations.connect import check as _check
from app.integrations.connect import compatibility_report
from app.integrations.errors import IntegrationError
from app.integrations.http import normalize_pin, parse_base, probe_fingerprint
from app.integrations.vault import CredentialVault, Entry, VaultError

STATE_TEXT = {
    "connected": "conectado", "not_configured": "não configurado", "credential_rejected": "credencial recusada",
    "identity_changed": "identidade do equipamento mudou", "unsupported_version": "versão não suportada",
    "unreachable": "inalcançável", "bad_response": "resposta inesperada", "vault_error": "cofre indisponível",
}


def _vault() -> CredentialVault:
    from app.core.config import get_settings

    return CredentialVault(Path(get_settings().integrations_dir))


def add(args: argparse.Namespace, vault: CredentialVault) -> int:
    parse_base(args.url)
    shown = probe_fingerprint(args.url, args.timeout)
    print(f"Identidade (SHA-256 da chave pública) apresentada por {args.url}:\n{shown}")
    if args.pin:
        if normalize_pin(args.pin) != shown:
            print("Erro: a impressão digital informada não confere com a do equipamento.", file=sys.stderr)
            return 1
    else:
        print("Confira esse valor no próprio equipamento (certificado do painel web).")
        if input("Digite 'sim' se for exatamente igual: ").strip().lower() != "sim":
            print("Cancelado: nada foi salvo.")
            return 1
    secret = os.environ.get(args.secret_env, "") if args.secret_env else getpass.getpass("Chave de API (somente leitura; não aparece): ")
    if not secret:
        print("Erro: chave de API vazia.", file=sys.stderr)
        return 1
    options = {"site": args.site} if args.site else {}
    if getattr(args, "username", None):
        if not registry.require(args.kind).local_account:
            print("Erro: --username só se aplica a sistemas com conta local (ex.: UniFi).", file=sys.stderr)
            return 1
        options.update(auth="classic", username=args.username)
    entry = Entry(args.kind, args.url.rstrip("/"), shown, secret, options)
    try:
        version, notes = _check(args.kind, entry, args.timeout)
    except IntegrationError as error:
        print(f"Erro: {STATE_TEXT.get(error.state, error.state)}. Nada foi salvo.", file=sys.stderr)
        return 1
    vault.put(args.kind, entry)
    print(f"Conectado. Versão: {version or 'não informada'}. Credencial guardada cifrada.")
    for note in notes:
        print(" -", note)
    return 0


def test(args: argparse.Namespace, vault: CredentialVault) -> int:
    code = 0
    for kind in ([args.kind] if args.kind else list(registry.kinds())):
        entry = vault.get(kind)
        if entry is None:
            print(f"{kind}: não configurado")
            continue
        try:
            version, notes = _check(kind, entry, args.timeout)
            print(f"{kind}: conectado (versão {version or 'não informada'})")
            for note in notes:
                print(" -", note)
        except IntegrationError as error:
            print(f"{kind}: {STATE_TEXT.get(error.state, error.state)}", file=sys.stderr)
            code = 1
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Integrações do NETRA Core (somente leitura).")
    parser.add_argument("--timeout", type=float, default=6.0)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("add")
    p.add_argument("kind", choices=registry.kinds())
    p.add_argument("--url", required=True, help="URL HTTPS base do equipamento (sem usuário, senha ou consulta).")
    p.add_argument("--pin", help="Impressão digital esperada (dispensa a confirmação interativa).")
    p.add_argument("--username", help="UniFi sem chave de API: usuário de uma conta LOCAL somente leitura (a senha vem como segredo).")
    p.add_argument("--secret-env", help="Lê a chave de API desta variável de ambiente em vez de pedir no terminal.")
    p.add_argument("--site", help="UniFi: nome, referência ou id do site (padrão: default).")
    t = sub.add_parser("test")
    t.add_argument("kind", nargs="?", choices=registry.kinds())
    rp = sub.add_parser("report")
    rp.add_argument("kind", choices=registry.kinds())
    sub.add_parser("list")
    r = sub.add_parser("remove")
    r.add_argument("kind", choices=registry.kinds())
    args = parser.parse_args(argv)
    try:
        vault = _vault()
        if args.command == "add":
            return add(args, vault)
        if args.command == "test":
            return test(args, vault)
        if args.command == "report":
            import json

            entry = vault.get(args.kind)
            if entry is None:
                print("Não configurado.", file=sys.stderr)
                return 1
            print(json.dumps(compatibility_report(entry, args.kind, args.timeout), indent=2, ensure_ascii=False))
            return 0
        if args.command == "list":
            for name in vault.names():
                entry = vault.get(name)
                print(f"{name}: {entry.url} (identidade fixada: {'sim' if entry.pin else 'não'})")
            return 0
        print("Removido." if vault.delete(args.kind) else "Não estava configurado.")
        return 0
    except (VaultError, ValueError, OSError, EOFError, KeyboardInterrupt) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 1
