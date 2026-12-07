"""Primitivas internas de credenciais; não implementam autenticação HTTP."""

import hashlib
import secrets

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

# Parâmetros iniciais do Argon2id: 64 MiB, 3 iterações, paralelismo 4.
_password_hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=4, type=Type.ID)


def hash_password(password: str) -> str:
    """Produz hash com salt aleatório; nunca registrar senha ou hash em logs."""
    if not password or len(password) > 256:
        raise ValueError("Senha fora dos limites permitidos.")
    return _password_hasher.hash(password)


def verify_password(password: str, encoded_hash: str) -> bool:
    """Falha fechada também para hashes inválidos das fixtures."""
    if not password or len(password) > 256:
        return False
    try:
        return _password_hasher.verify(encoded_hash, password)
    except (InvalidHashError, VerifyMismatchError, VerificationError):
        return False


def generate_token() -> str:
    """Gera token opaco a partir de 32 bytes criptograficamente aleatórios."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Retorna SHA-256 para armazenamento de tokens opacos aleatórios."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
