"""Backup e restauração do Core: banco SQLite e, opcionalmente, a identidade TLS.

O arquivo é um tar.gz com manifesto (SHA-256 de cada parte, revisão do schema). Como pode conter a chave
privada do Core, a cifra com senha (scrypt + AES-256-GCM) é exigida quando o TLS é incluído, a menos que o
operador aceite texto claro explicitamente. A restauração nunca sobrescreve sem ``--force`` e, com ele,
move o conteúdo anterior para ``*.bak-<data>`` em vez de apagá-lo.
"""

import argparse
import getpass
import hashlib
import io
import json
import os
import sqlite3
import sys
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from app.tls_setup import CERT_NAME, KEY_NAME

MAGIC = b"NETRABK1"
FORMAT = 1
DB_MEMBER = "netra.db"
MANIFEST = "manifest.json"
ALLOWED = {DB_MEMBER, KEY_NAME, CERT_NAME}
MAX_MEMBER_BYTES = 1 << 30


class BackupError(Exception):
    """Falha esperada de backup ou restauração, com mensagem para o operador."""


def _scrypt(passphrase: str, salt: bytes) -> bytes:
    return Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(passphrase.encode())


def _encrypt(blob: bytes, passphrase: str) -> bytes:
    salt, nonce = os.urandom(16), os.urandom(12)
    return MAGIC + salt + nonce + AESGCM(_scrypt(passphrase, salt)).encrypt(nonce, blob, MAGIC)


def _decrypt(data: bytes, passphrase: str | None) -> bytes:
    if not data.startswith(MAGIC):
        if data[:2] != b"\x1f\x8b":
            raise BackupError("Arquivo não reconhecido como backup do NETRA.")
        return data
    if not passphrase:
        raise BackupError("Backup cifrado: informe a senha.")
    if len(data) < len(MAGIC) + 28:
        raise BackupError("Backup truncado.")
    salt, nonce, body = data[8:24], data[24:36], data[36:]
    try:
        return AESGCM(_scrypt(passphrase, salt)).decrypt(nonce, body, MAGIC)
    except InvalidTag:
        raise BackupError("Senha incorreta ou backup adulterado.") from None


def _snapshot(db_path: Path) -> bytes:
    """Cópia consistente (API de backup do SQLite) validada com integrity_check."""
    if not db_path.is_file():
        raise BackupError(f"Banco não encontrado: {db_path}")
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory) / "snapshot.db"
        source = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        copy = sqlite3.connect(target)
        try:
            source.backup(copy)
        finally:
            source.close()
            copy.close()
        return _validated(target)


def _validated(path: Path) -> bytes:
    check = sqlite3.connect(path)
    try:
        if check.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise BackupError("O banco não passou na verificação de integridade.")
    except sqlite3.DatabaseError as error:
        raise BackupError(f"Banco inválido: {error}") from None
    finally:
        check.close()
    return path.read_bytes()


def _revision(db_bytes: bytes) -> str | None:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "r.db"
        path.write_bytes(db_bytes)
        connection = sqlite3.connect(path)
        try:
            row = connection.execute("SELECT version_num FROM alembic_version").fetchone()
        except sqlite3.DatabaseError:
            return None
        finally:
            connection.close()
        return row[0] if row else None


def _pack(parts: dict[str, bytes]) -> tuple[bytes, dict]:
    manifest = {"format": FORMAT, "created_at": datetime.now(timezone.utc).isoformat(),
                "schema_revision": _revision(parts[DB_MEMBER]),
                "files": {name: hashlib.sha256(data).hexdigest() for name, data in parts.items()}}
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for name, data in [(MANIFEST, json.dumps(manifest, indent=2).encode()), *parts.items()]:
            info = tarfile.TarInfo(name)
            info.size, info.mode, info.mtime = len(data), 0o600, 0
            archive.addfile(info, io.BytesIO(data))
    return buffer.getvalue(), manifest


def _unpack(blob: bytes) -> tuple[dict, dict[str, bytes]]:
    parts: dict[str, bytes] = {}
    try:
        with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as archive:
            for member in archive.getmembers():
                if not member.isfile() or member.name in parts or member.name not in ALLOWED | {MANIFEST} \
                        or member.size > MAX_MEMBER_BYTES:
                    raise BackupError(f"Conteúdo inesperado no backup: {member.name!r}.")
                parts[member.name] = archive.extractfile(member).read()
    except (tarfile.TarError, EOFError, OSError) as error:
        raise BackupError(f"Backup corrompido: {error}") from None
    if MANIFEST not in parts or DB_MEMBER not in parts:
        raise BackupError("Backup incompleto.")
    try:
        manifest = json.loads(parts.pop(MANIFEST))
        expected = manifest["files"]
    except (ValueError, KeyError, TypeError):
        raise BackupError("Manifesto inválido.") from None
    if manifest.get("format") != FORMAT or set(expected) != set(parts):
        raise BackupError("Manifesto não corresponde ao conteúdo.")
    for name, data in parts.items():
        if hashlib.sha256(data).hexdigest() != expected[name]:
            raise BackupError(f"Soma de verificação divergente em {name}.")
    return manifest, parts


def create(db_path: Path, out: Path, *, tls_dir: Path | None = None, passphrase: str | None = None,
           allow_plaintext: bool = False) -> dict:
    parts = {DB_MEMBER: _snapshot(db_path)}
    if tls_dir is not None:
        for name in (KEY_NAME, CERT_NAME):
            if not (tls_dir / name).is_file():
                raise BackupError(f"Identidade TLS incompleta: falta {tls_dir / name}.")
            parts[name] = (tls_dir / name).read_bytes()
        if not passphrase and not allow_plaintext:
            raise BackupError("O backup incluiria a chave privada: use senha ou aceite texto claro explicitamente.")
    blob, manifest = _pack(parts)
    data = _encrypt(blob, passphrase) if passphrase else blob
    try:
        descriptor = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raise BackupError(f"{out} já existe; escolha outro nome.") from None
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(data)
    manifest["encrypted"] = bool(passphrase)
    return manifest


def verify(path: Path, *, passphrase: str | None = None) -> dict:
    manifest, parts = _unpack(_decrypt(path.read_bytes(), passphrase))
    with tempfile.TemporaryDirectory() as directory:
        probe = Path(directory) / "probe.db"
        probe.write_bytes(parts[DB_MEMBER])
        _validated(probe)
    return manifest


def _aside(path: Path, stamp: str) -> None:
    for suffix in ("", "-wal", "-shm"):
        old = Path(str(path) + suffix)
        if old.exists():
            old.replace(Path(f"{old}.bak-{stamp}"))


def restore(path: Path, db_path: Path, *, tls_dir: Path | None = None, passphrase: str | None = None,
            force: bool = False) -> dict:
    manifest = verify(path, passphrase=passphrase)
    _, parts = _unpack(_decrypt(path.read_bytes(), passphrase))
    targets = {db_path: parts[DB_MEMBER]}
    if tls_dir is not None:
        if KEY_NAME not in parts:
            raise BackupError("O backup não contém a identidade TLS.")
        targets |= {tls_dir / KEY_NAME: parts[KEY_NAME], tls_dir / CERT_NAME: parts[CERT_NAME]}
    existing = [target for target in targets if target.exists()]
    if existing and not force:
        raise BackupError("Já existem arquivos no destino: " + ", ".join(map(str, existing)) + ". Use --force para movê-los de lado.")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    for target, data in targets.items():
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        temporary = target.with_name(target.name + ".restoring")
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
        if target.exists():
            _aside(target, stamp)
        os.replace(temporary, target)
        os.chmod(target, 0o644 if target.name == CERT_NAME else 0o600)
    return manifest


def _passphrase(args: argparse.Namespace, confirm: bool) -> str | None:
    if args.passphrase_env:
        value = os.environ.get(args.passphrase_env)
        if not value:
            raise BackupError(f"A variável {args.passphrase_env} está vazia ou ausente.")
        return value
    if args.ask_passphrase:
        value = getpass.getpass("Senha do backup: ")
        if confirm and value != getpass.getpass("Confirme a senha: "):
            raise BackupError("As senhas não coincidem.")
        if not value:
            raise BackupError("Senha vazia.")
        return value
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Backup e restauração do NETRA Core.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("create", "verify", "restore"):
        p = sub.add_parser(name)
        p.add_argument("file", type=Path)
        p.add_argument("--passphrase-env", help="Nome da variável de ambiente com a senha.")
        p.add_argument("--ask-passphrase", action="store_true", help="Pede a senha no terminal.")
        if name != "verify":
            p.add_argument("--tls-dir", type=Path, help="Inclui/restaura a identidade TLS (chave e certificado).")
        if name == "create":
            p.add_argument("--allow-plaintext", action="store_true", help="Aceita backup com chave privada sem cifra.")
        if name == "restore":
            p.add_argument("--db-path", type=Path, required=True)
            p.add_argument("--force", action="store_true", help="Move arquivos existentes para *.bak-<data>.")
    args = parser.parse_args(argv)
    try:
        passphrase = _passphrase(args, confirm=args.command == "create")
        if args.command == "create":
            from app.db import engine

            if engine.dialect.name != "sqlite" or not engine.url.database:
                raise BackupError("Backup suportado apenas para SQLite em arquivo.")
            info = create(Path(engine.url.database), args.file, tls_dir=args.tls_dir, passphrase=passphrase,
                          allow_plaintext=args.allow_plaintext)
        elif args.command == "verify":
            info = verify(args.file, passphrase=passphrase)
        else:
            info = restore(args.file, args.db_path, tls_dir=args.tls_dir, passphrase=passphrase, force=args.force)
    except (BackupError, OSError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 1
    print(f"OK ({args.command}). Schema: {info.get('schema_revision')}. Partes: {', '.join(info['files'])}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
