import os

import pytest

from app import serve, tls_setup


def test_valid_configuration_uses_tls_files_and_no_access_log(tmp_path):
    tls_setup.generate(tmp_path, ["core.local"])
    config = serve.build_config(tmp_path, "127.0.0.1", 8443)
    assert config["ssl_certfile"].endswith(tls_setup.CERT_NAME) and config["ssl_keyfile"].endswith(tls_setup.KEY_NAME)
    assert config["access_log"] is False and config["app"] == "app.main:app"


def test_missing_certificate_is_refused_with_instruction(tmp_path):
    with pytest.raises(FileNotFoundError, match="tls_setup"):
        serve.build_config(tmp_path, "127.0.0.1", 8443)


@pytest.mark.skipif(os.name != "posix", reason="Permissões POSIX")
def test_world_readable_key_is_refused(tmp_path):
    tls_setup.generate(tmp_path, ["core.local"])
    (tmp_path / tls_setup.KEY_NAME).chmod(0o644)
    with pytest.raises(PermissionError):
        serve.build_config(tmp_path, "127.0.0.1", 8443)


@pytest.mark.parametrize("port", [0, 70000, -1])
def test_invalid_port_is_refused(tmp_path, port):
    tls_setup.generate(tmp_path, ["core.local"])
    with pytest.raises(ValueError):
        serve.build_config(tmp_path, "127.0.0.1", port)


def test_cli_check_mode_warns_when_exposed_to_network(tmp_path, capsys):
    tls_setup.generate(tmp_path, ["core.local"])
    assert serve.main(["--tls-dir", str(tmp_path), "--check"]) == 0
    assert capsys.readouterr().err == ""
    assert serve.main(["--tls-dir", str(tmp_path), "--host", "0.0.0.0", "--check"]) == 0
    assert "não exponha" in capsys.readouterr().err.lower()
    assert serve.main(["--tls-dir", str(tmp_path / "nada"), "--check"]) == 1
