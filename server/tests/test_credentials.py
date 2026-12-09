import pytest

from app.core.credentials import (
    generate_token,
    hash_password,
    hash_token,
    verify_password,
)


def test_password_hash_salted_and_verifiable() -> None:
    first = hash_password("senha-sintetica")
    second = hash_password("senha-sintetica")
    assert first.startswith("$argon2id$")
    assert first != second
    assert verify_password("senha-sintetica", first)
    assert not verify_password("outra-senha", first)


def test_invalid_password_or_hash_fails_closed() -> None:
    assert not verify_password("senha", "hash-invalido")
    assert not verify_password("", "hash-invalido")
    with pytest.raises(ValueError):
        hash_password("")
    with pytest.raises(ValueError):
        hash_password("a" * 257)


def test_random_tokens_and_hashes() -> None:
    tokens = {generate_token() for _ in range(100)}
    assert len(tokens) == 100
    for token in tokens:
        assert len(token) == 43
        assert len(hash_token(token)) == 64
        assert hash_token(token) != token
        assert hash_token(token) == hash_token(token)
