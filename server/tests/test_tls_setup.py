import hashlib
import os
import stat

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import serialization

from app import tls_setup


def independent_fingerprint(path):
    cert = x509.load_pem_x509_certificate(path.read_bytes())
    der = cert.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    return ":".join(f"{b:02X}" for b in hashlib.sha256(der).digest())


def test_generates_certificate_with_names_and_private_key(tmp_path):
    cert = tls_setup.generate(tmp_path / "tls", ["core.local", "192.168.50.10"])
    san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    assert san.get_values_for_type(x509.DNSName) == ["core.local"]
    assert [str(i) for i in san.get_values_for_type(x509.IPAddress)] == ["192.168.50.10"]
    assert cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca is False
    if os.name == "posix":
        assert stat.S_IMODE((tmp_path / "tls" / tls_setup.KEY_NAME).stat().st_mode) == 0o600
    assert tls_setup.fingerprint(cert) == independent_fingerprint(tmp_path / "tls" / tls_setup.CERT_NAME)
    assert len(tls_setup.fingerprint(cert).split(":")) == 32


def test_renew_keeps_fingerprint_and_overwrite_is_refused(tmp_path):
    first = tls_setup.generate(tmp_path, ["core.local"])
    with pytest.raises(FileExistsError):
        tls_setup.generate(tmp_path, ["core.local"])
    renewed = tls_setup.generate(tmp_path, ["core.local", "10.0.0.5"], renew=True)
    assert tls_setup.fingerprint(renewed) == tls_setup.fingerprint(first)
    assert renewed.serial_number != first.serial_number


def test_renew_without_key_refuses_to_change_identity(tmp_path):
    tls_setup.generate(tmp_path, ["core.local"])
    (tmp_path / tls_setup.KEY_NAME).unlink()
    with pytest.raises(FileNotFoundError):
        tls_setup.generate(tmp_path, ["core.local"], renew=True)


@pytest.mark.parametrize("names", [[], ["não é nome"], ["-ruim.local"], ["a" * 300], ["x"] * 21])
def test_rejects_invalid_names(tmp_path, names):
    with pytest.raises(ValueError):
        tls_setup.generate(tmp_path, names)
    assert not (tmp_path / tls_setup.KEY_NAME).exists()


def test_cli_prints_fingerprint_without_leaking_key(tmp_path, capsys):
    assert tls_setup.main(["--dir", str(tmp_path), "--name", "core.local"]) == 0
    first = capsys.readouterr().out
    assert tls_setup.main(["--dir", str(tmp_path), "--show"]) == 0
    assert first == capsys.readouterr().out
    assert "BEGIN" not in first
    assert tls_setup.main(["--dir", str(tmp_path), "--name", "core.local"]) == 1
