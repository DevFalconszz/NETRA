"""Cofre local de credenciais de integração (SEC-15).

Arquivo cifrado (AES-256-GCM) com a chave em outro arquivo ``0600``, ambos em diretório ``0700``. Protege contra
cópia acidental do arquivo de dados, backup e leitura por outros usuários; **não** protege contra quem já
controla a conta do sistema que executa o Core (limite documentado). A chave nunca é regenerada sobre dados
existentes: sem ela, o cofre recusa abrir em vez de perder credenciais em silêncio.
"""

import json
import os
import re
import secrets
from dataclasses import dataclass, field
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY_FILE = "vault.key"
DATA_FILE = "vault.enc"
MAGIC = b"NIV1"
AAD = b"netra.integrations.v1"
_NAME = re.compile(r"[a-z][a-z0-9_-]{0,31}\Z")


class VaultError(Exception):
    pass


@dataclass(frozen=True)
class Entry:
    kind: str
    url: str
    pin: str | None
    secret: str = field(repr=False)
    options: dict = field(default_factory=dict)


class CredentialVault:
    def __init__(self, directory: Path):
        self.directory = Path(directory)

    # ---- chave e arquivo ----
    def _check_directory(self, create: bool) -> None:
        if not self.directory.exists():
            if not create:
                return
            self.directory.mkdir(parents=True, mode=0o700)
        if os.name == "posix" and self.directory.stat().st_mode & 0o077:
            raise VaultError(f"O diretório do cofre deve ser privado (0700): {self.directory}")

    def _key(self, create: bool) -> bytes | None:
        path = self.directory / KEY_FILE
        if path.exists():
            if os.name == "posix" and path.stat().st_mode & 0o077:
                raise VaultError("A chave do cofre está acessível a outros usuários; use chmod 600.")
            key = path.read_bytes()
            if len(key) != 32:
                raise VaultError("Chave do cofre inválida.")
            return key
        if (self.directory / DATA_FILE).exists():
            raise VaultError("Dados do cofre existem, mas a chave está ausente: restaure-a do backup.")
        if not create:
            return None
        key = secrets.token_bytes(32)
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(key)
        return key

    def _load(self) -> dict:
        self._check_directory(create=False)
        data_path = self.directory / DATA_FILE
        if not data_path.exists():
            return {}
        key = self._key(create=False)
        blob = data_path.read_bytes()
        if key is None or not blob.startswith(MAGIC) or len(blob) < len(MAGIC) + 28:
            raise VaultError("Cofre ilegível ou adulterado.")
        try:
            plain = AESGCM(key).decrypt(blob[4:16], blob[16:], AAD)
            data = json.loads(plain)
        except (InvalidTag, ValueError):
            raise VaultError("Cofre ilegível ou adulterado.") from None
        return data if isinstance(data, dict) else {}

    def _save(self, data: dict) -> None:
        self._check_directory(create=True)
        key = self._key(create=True)
        nonce = secrets.token_bytes(12)
        blob = MAGIC + nonce + AESGCM(key).encrypt(nonce, json.dumps(data).encode(), AAD)
        temporary = self.directory / (DATA_FILE + ".tmp")
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(blob)
        os.replace(temporary, self.directory / DATA_FILE)

    # ---- API ----
    def names(self) -> list[str]:
        return sorted(self._load())

    def get(self, name: str) -> Entry | None:
        raw = self._load().get(name)
        if raw is None:
            return None
        return Entry(raw["kind"], raw["url"], raw.get("pin"), raw["secret"], raw.get("options", {}))

    def put(self, name: str, entry: Entry) -> None:
        if not _NAME.fullmatch(name):
            raise VaultError("Nome inválido (use letras minúsculas, números, '-' ou '_').")
        from app.integrations import registry  # import tardio: o registro importa os adaptadores

        if entry.kind not in registry.kinds():
            raise VaultError("Tipo de integração desconhecido.")
        if not entry.secret or len(entry.secret) > 512 or any(c in entry.secret for c in "\r\n"):
            raise VaultError("Credencial vazia, longa demais ou com quebra de linha.")
        data = self._load()
        data[name] = {"kind": entry.kind, "url": entry.url, "pin": entry.pin, "secret": entry.secret, "options": entry.options}
        self._save(data)

    def delete(self, name: str) -> bool:
        data = self._load()
        if name not in data:
            return False
        del data[name]
        self._save(data)
        return True
