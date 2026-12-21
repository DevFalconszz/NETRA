"""Certificado local do Core e impressão digital para o app confiar nele.

Gera um par autoassinado (EC P-256) para uso em rede privada. A identidade que o app
fixa é o SHA-256 da chave pública (SPKI), exibido aqui e conferido pelo operador no
celular. Renovar mantém a chave e, portanto, a impressão digital.
"""

import argparse
import hashlib
import ipaddress
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

KEY_NAME = "netra-core.key"
CERT_NAME = "netra-core.crt"
_DNS = re.compile(r"^(?=.{1,253}$)([A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?)(\.[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*$")


def fingerprint(certificate: x509.Certificate) -> str:
    """SHA-256 da chave pública (SubjectPublicKeyInfo DER) em hex maiúsculo separado por ':'."""
    spki = certificate.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    digest = hashlib.sha256(spki).hexdigest().upper()
    return ":".join(digest[i:i + 2] for i in range(0, len(digest), 2))


def _san(names: list[str]) -> list[x509.GeneralName]:
    if not names or len(names) > 20:
        raise ValueError("Informe de 1 a 20 nomes ou endereços para o certificado.")
    result: list[x509.GeneralName] = []
    for name in names:
        try:
            result.append(x509.IPAddress(ipaddress.ip_address(name)))
        except ValueError:
            if not _DNS.fullmatch(name):
                raise ValueError(f"Nome inválido: {name!r}.") from None
            result.append(x509.DNSName(name))
    return result


def _write_private(path: Path, data: bytes) -> None:
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(data)
    os.chmod(path, 0o600)  # sem efeito no Windows: proteja o diretório com ACL


def generate(directory: Path, names: list[str], *, renew: bool = False, days: int = 825) -> x509.Certificate:
    if not 1 <= days <= 3650:
        raise ValueError("A validade deve estar entre 1 e 3650 dias.")
    san = _san(names)
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    key_path, cert_path = directory / KEY_NAME, directory / CERT_NAME
    if key_path.exists() or cert_path.exists():
        if not renew:
            raise FileExistsError("Já existe certificado neste diretório; use --renew para renovar mantendo a chave.")
        if not key_path.exists():
            raise FileNotFoundError("Chave ausente: sem ela a impressão digital mudaria. Remova os arquivos e gere novamente.")
        key = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
        if not isinstance(key, ec.EllipticCurvePrivateKey):
            raise ValueError("Chave existente não é EC P-256.")
    else:
        key = ec.generate_private_key(ec.SECP256R1())
        _write_private(key_path, key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "NETRA Core"), x509.NameAttribute(NameOID.ORGANIZATION_NAME, "NETRA (local)")])
    now = datetime.now(timezone.utc)
    certificate = (
        x509.CertificateBuilder().subject_name(subject).issuer_name(subject).public_key(key.public_key())
        .serial_number(x509.random_serial_number()).not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=days))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.KeyUsage(digital_signature=True, content_commitment=False, key_encipherment=False, data_encipherment=False,
                                     key_agreement=False, key_cert_sign=False, crl_sign=False, encipher_only=False, decipher_only=False), critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.SubjectAlternativeName(san), critical=False)
        .sign(key, hashes.SHA256())
    )
    cert_path.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    return certificate


def show(directory: Path) -> x509.Certificate:
    return x509.load_pem_x509_certificate((directory / CERT_NAME).read_bytes())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gera ou exibe o certificado local do NETRA Core.")
    parser.add_argument("--dir", type=Path, required=True, help="Diretório privado para chave e certificado.")
    parser.add_argument("--name", action="append", default=[], help="Nome DNS ou IP do Core (repita para vários).")
    parser.add_argument("--renew", action="store_true", help="Renova o certificado mantendo a chave.")
    parser.add_argument("--show", action="store_true", help="Apenas exibe a impressão digital existente.")
    args = parser.parse_args(argv)
    try:
        certificate = show(args.dir) if args.show else generate(args.dir, args.name, renew=args.renew)
    except (OSError, ValueError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 1
    print("Impressão digital da chave (SHA-256) — confira no app antes de confirmar:")
    print(fingerprint(certificate))
    print(f"Certificado: {args.dir / CERT_NAME}\nChave privada: {args.dir / KEY_NAME} (não compartilhe)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
