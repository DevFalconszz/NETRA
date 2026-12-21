import sqlite3

import pytest

from app import backup, tls_setup


@pytest.fixture
def source(tmp_path):
    db = tmp_path / "dados" / "netra.db"
    db.parent.mkdir()
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE alembic_version (version_num TEXT)")
    con.execute("INSERT INTO alembic_version VALUES ('0004')")
    con.execute("CREATE TABLE assets (name TEXT)")
    con.execute("INSERT INTO assets VALUES ('SW-CORE-SINTETICO')")
    con.commit()
    con.close()
    tls = tmp_path / "tls"
    tls_setup.generate(tls, ["core.local"])
    return db, tls


def names(db):
    con = sqlite3.connect(db)
    try:
        return [row[0] for row in con.execute("SELECT name FROM assets")]
    finally:
        con.close()


def test_encrypted_roundtrip_restores_database_and_identity(tmp_path, source):
    db, tls = source
    out = tmp_path / "b.nbk"
    info = backup.create(db, out, tls_dir=tls, passphrase="senha-de-teste-forte")
    assert info["schema_revision"] == "0004" and info["encrypted"]
    assert b"PRIVATE KEY" not in out.read_bytes() and out.stat().st_mode & 0o777 == 0o600
    backup.verify(out, passphrase="senha-de-teste-forte")
    new_db, new_tls = tmp_path / "novo" / "netra.db", tmp_path / "novo" / "tls"
    backup.restore(out, new_db, tls_dir=new_tls, passphrase="senha-de-teste-forte")
    assert names(new_db) == ["SW-CORE-SINTETICO"]
    assert (new_tls / tls_setup.KEY_NAME).read_bytes() == (tls / tls_setup.KEY_NAME).read_bytes()
    assert (new_tls / tls_setup.KEY_NAME).stat().st_mode & 0o777 == 0o600
    assert new_db.stat().st_mode & 0o777 == 0o600


def test_wrong_passphrase_and_tampering_are_rejected(tmp_path, source):
    db, tls = source
    out = tmp_path / "b.nbk"
    backup.create(db, out, tls_dir=tls, passphrase="senha-de-teste-forte")
    with pytest.raises(backup.BackupError, match="Senha incorreta"):
        backup.verify(out, passphrase="outra")
    with pytest.raises(backup.BackupError, match="informe a senha"):
        backup.verify(out)
    raw = bytearray(out.read_bytes())
    raw[-5] ^= 0xFF
    out.write_bytes(bytes(raw))
    with pytest.raises(backup.BackupError):
        backup.verify(out, passphrase="senha-de-teste-forte")


def test_private_key_requires_encryption_or_explicit_consent(tmp_path, source):
    db, tls = source
    with pytest.raises(backup.BackupError, match="chave privada"):
        backup.create(db, tmp_path / "x.nbk", tls_dir=tls)
    backup.create(db, tmp_path / "x.nbk", tls_dir=tls, allow_plaintext=True)
    backup.create(db, tmp_path / "so-banco.nbk")  # sem TLS não há chave a proteger
    assert not (tmp_path / "x.nbk").read_bytes().startswith(backup.MAGIC)


def test_restore_never_overwrites_without_force_and_keeps_previous(tmp_path, source):
    db, _ = source
    out = tmp_path / "b.nbk"
    backup.create(db, out)
    with pytest.raises(backup.BackupError, match="--force"):
        backup.restore(out, db)
    con = sqlite3.connect(db)
    con.execute("INSERT INTO assets VALUES ('depois-do-backup')")
    con.commit()
    con.close()
    backup.restore(out, db, force=True)
    assert names(db) == ["SW-CORE-SINTETICO"]
    kept = list(db.parent.glob("netra.db.bak-*"))
    assert len(kept) == 1 and "depois-do-backup" in names(kept[0])


def test_create_does_not_overwrite_and_missing_database_fails(tmp_path, source):
    db, _ = source
    out = tmp_path / "b.nbk"
    backup.create(db, out)
    with pytest.raises(backup.BackupError, match="já existe"):
        backup.create(db, out)
    with pytest.raises(backup.BackupError, match="não encontrado"):
        backup.create(tmp_path / "nada.db", tmp_path / "y.nbk")


def test_corrupt_inputs_are_rejected(tmp_path, source):
    junk = tmp_path / "junk"
    junk.write_bytes(b"isto nao e um backup")
    with pytest.raises(backup.BackupError, match="não reconhecido"):
        backup.verify(junk)
    import io
    import tarfile

    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        info = tarfile.TarInfo("../fora.txt")
        info.size = 1
        archive.addfile(info, io.BytesIO(b"x"))
    evil = tmp_path / "evil"
    evil.write_bytes(buffer.getvalue())
    with pytest.raises(backup.BackupError, match="inesperado"):
        backup.verify(evil)


def test_cli_create_verify_restore(tmp_path, source, monkeypatch, capsys):
    db, tls = source
    from sqlalchemy import create_engine

    import app.db as appdb

    monkeypatch.setattr(appdb, "engine", create_engine(f"sqlite:///{db}"))
    monkeypatch.setenv("NETRA_TEST_PASS", "senha-de-teste-forte")
    out = tmp_path / "cli.nbk"
    assert backup.main(["create", str(out), "--tls-dir", str(tls), "--passphrase-env", "NETRA_TEST_PASS"]) == 0
    assert backup.main(["verify", str(out), "--passphrase-env", "NETRA_TEST_PASS"]) == 0
    target = tmp_path / "r" / "netra.db"
    assert backup.main(["restore", str(out), "--db-path", str(target), "--passphrase-env", "NETRA_TEST_PASS"]) == 0
    assert names(target) == ["SW-CORE-SINTETICO"]
    assert backup.main(["restore", str(out), "--db-path", str(target), "--passphrase-env", "NETRA_TEST_PASS"]) == 1
    assert "--force" in capsys.readouterr().err
