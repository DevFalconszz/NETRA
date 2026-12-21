import os

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import setup, tls_setup
from app.models import InstallationSetup, User


def run(tmp_path, engine, **overrides):
    calls = {"migrate": 0, "ask": 0}

    def migrate():
        calls["migrate"] += 1

    def ask():
        calls["ask"] += 1
        return "admin.teste", "senha-sintetica-123"

    kwargs = dict(tls_dir=tmp_path / "tls", names=["core.local"], database=engine, migrate=migrate, ask_admin=ask)
    kwargs.update(overrides)
    return setup.run_setup(**kwargs), calls


def test_first_run_creates_certificate_and_single_admin(tmp_path, migrated_engine):
    report, calls = run(tmp_path, migrated_engine)
    assert report.certificate_created and report.admin_created and not report.already_initialized
    assert calls == {"migrate": 1, "ask": 1}
    assert report.fingerprint == tls_setup.fingerprint(tls_setup.show(tmp_path / "tls"))
    with Session(migrated_engine) as db:
        assert db.scalar(select(func.count()).select_from(User)) == 1
        assert db.get(InstallationSetup, 1) is not None


def test_rerun_is_idempotent_and_never_asks_for_a_second_admin(tmp_path, migrated_engine):
    first, _ = run(tmp_path, migrated_engine)
    second, calls = run(tmp_path, migrated_engine)
    assert second.already_initialized and not second.admin_created and not second.certificate_created
    assert calls["ask"] == 0
    assert second.fingerprint == first.fingerprint  # identidade preservada
    with Session(migrated_engine) as db:
        assert db.scalar(select(func.count()).select_from(User)) == 1


def test_interrupted_admin_step_can_resume_without_changing_identity(tmp_path, migrated_engine):
    def refuse():
        raise ValueError("Cancelado pelo operador.")

    with pytest.raises(ValueError):
        run(tmp_path, migrated_engine, ask_admin=refuse)
    pending = tls_setup.fingerprint(tls_setup.show(tmp_path / "tls"))
    with Session(migrated_engine) as db:
        assert db.get(InstallationSetup, 1) is None
    resumed, _ = run(tmp_path, migrated_engine)
    assert resumed.admin_created and not resumed.certificate_created
    assert resumed.fingerprint == pending


def test_weak_password_does_not_leave_partial_installation(tmp_path, migrated_engine):
    with pytest.raises(ValueError):
        run(tmp_path, migrated_engine, ask_admin=lambda: ("admin.teste", "curta"))
    with Session(migrated_engine) as db:
        assert db.scalar(select(func.count()).select_from(User)) == 0
        assert db.get(InstallationSetup, 1) is None


def test_incomplete_certificate_pair_is_refused_before_any_change(tmp_path, migrated_engine):
    tls_setup.generate(tmp_path / "tls", ["core.local"])
    (tmp_path / "tls" / tls_setup.CERT_NAME).unlink()
    with pytest.raises(FileExistsError):
        run(tmp_path, migrated_engine)
    with Session(migrated_engine) as db:
        assert db.get(InstallationSetup, 1) is None


def test_invalid_name_aborts_without_creating_admin(tmp_path, migrated_engine):
    with pytest.raises(ValueError):
        run(tmp_path, migrated_engine, names=["nome inválido"])
    with Session(migrated_engine) as db:
        assert db.scalar(select(func.count()).select_from(User)) == 0


def test_database_file_and_directory_are_private(tmp_path):
    from sqlalchemy import create_engine

    if os.name != "posix":
        pytest.skip("Permissões POSIX")
    engine = create_engine(f"sqlite:///{tmp_path / 'dados' / 'netra.db'}")
    (tmp_path / "dados").mkdir()
    (tmp_path / "dados" / "netra.db").write_bytes(b"")
    setup._protect_database(engine)
    assert (tmp_path / "dados").stat().st_mode & 0o777 == 0o700
    assert (tmp_path / "dados" / "netra.db").stat().st_mode & 0o777 == 0o600


def test_no_http_route_exposes_provisioning():
    from app.main import app

    paths = " ".join(getattr(route, "path", "") for route in app.routes).lower()
    assert not any(word in paths for word in ("setup", "provision", "install", "admin/create", "first"))
