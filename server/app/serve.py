"""Sobe o Core em HTTPS com o certificado gerado por `app.tls_setup`.

Recusa iniciar com chave privada legível por outros usuários (POSIX) ou sem certificado,
para que o app nunca precise falar com o Core em HTTP.
"""

import argparse
import os
import stat
import sys
from pathlib import Path

from app.tls_setup import CERT_NAME, KEY_NAME


def build_config(tls_dir: Path, host: str, port: int) -> dict:
    if not 1 <= port <= 65535:
        raise ValueError("Porta inválida.")
    key, cert = tls_dir / KEY_NAME, tls_dir / CERT_NAME
    if not key.is_file() or not cert.is_file():
        raise FileNotFoundError(f"Gere o certificado antes: python -m app.tls_setup --dir {tls_dir} --name <nome ou IP>")
    if os.name == "posix" and stat.S_IMODE(key.stat().st_mode) & 0o077:
        raise PermissionError(f"A chave {key} está acessível a outros usuários; use chmod 600.")
    return {"app": "app.main:app", "host": host, "port": port, "ssl_keyfile": str(key),
            "ssl_certfile": str(cert), "access_log": False}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Executa o NETRA Core com HTTPS.")
    parser.add_argument("--tls-dir", type=Path, required=True)
    parser.add_argument("--host", default="127.0.0.1", help="Use 0.0.0.0 só em rede local confiável.")
    parser.add_argument("--port", type=int, default=8443)
    parser.add_argument("--check", action="store_true", help="Valida a configuração e sai sem iniciar.")
    args = parser.parse_args(argv)
    try:
        config = build_config(args.tls_dir, args.host, args.port)
    except (OSError, ValueError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 1
    if args.host not in ("127.0.0.1", "::1", "localhost"):
        print("Aviso: o Core ficará acessível na rede. Não exponha à internet; veja docs/RUNBOOK.md.", file=sys.stderr)
    if args.check:
        print("Configuração válida.")
        return 0
    import uvicorn

    uvicorn.run(**config)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
