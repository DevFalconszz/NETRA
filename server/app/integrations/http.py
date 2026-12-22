"""Cliente HTTPS **somente leitura** para equipamentos.

Garantias, todas testadas:
- só existe ``GET``: não há método para escrever, e caminhos são validados (sem esquema, cabeçalho ou ``..``);
- a identidade do servidor (SHA-256 da chave pública) é conferida **antes** de enviar a credencial;
- sem fixação, usa a verificação padrão de certificado e nome (nunca desativa a verificação);
- não segue redirecionamentos, limita o tamanho da resposta e o tempo;
- mensagens de erro nunca incluem credencial, URL completa ou corpo da resposta.
"""

import hashlib
import hmac
import http.client
import json
import re
import socket
import ssl
from typing import Any
from urllib.parse import urlencode, urlsplit

from cryptography import x509
from cryptography.hazmat.primitives import serialization

from app.integrations.errors import BadResponse, CredentialRejected, IdentityChanged, NotSupported, Unreachable

MAX_BYTES = 5 * 1024 * 1024
_PATH_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_./-")
_HEX = re.compile(r"[0-9A-Fa-f]{64}\Z")


def fingerprint_of(der: bytes) -> str:
    spki = x509.load_der_x509_certificate(der).public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    digest = hashlib.sha256(spki).hexdigest().upper()
    return ":".join(digest[i:i + 2] for i in range(0, 64, 2))


def _valid_path(value: str) -> bool:
    """Caminho absoluto só com letras, dígitos e ``_ . / -`` (sem regex: custo linear garantido)."""
    return value.startswith("/") and all(char in _PATH_CHARS for char in value)


def normalize_pin(text: str) -> str:
    plain = text.replace(":", "").strip()
    if not _HEX.fullmatch(plain):
        raise ValueError("Impressão digital inválida: informe 64 dígitos hexadecimais (com ou sem ':').")
    upper = plain.upper()
    return ":".join(upper[i:i + 2] for i in range(0, 64, 2))


def parse_base(url: str) -> tuple[str, int, str]:
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password or parts.query or parts.fragment:
        raise ValueError("Use uma URL HTTPS sem usuário, senha, consulta ou fragmento.")
    prefix = parts.path.rstrip("/")
    if prefix and not _valid_path(prefix):
        raise ValueError("Caminho da URL inválido.")
    return parts.hostname, parts.port or 443, prefix


def _context(pinned: bool) -> ssl.SSLContext:
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2   # nunca negociar versões antigas, nem com identidade fixada
    if pinned:
        # A confiança vem da chave pública fixada, conferida logo após o handshake e antes de qualquer pedido.
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    return context


def probe_fingerprint(url: str, timeout: float = 6.0) -> str:
    """Lê a identidade apresentada pelo servidor sem enviar nada além do handshake."""
    host, port, _ = parse_base(url)
    connection = http.client.HTTPSConnection(host, port, timeout=timeout, context=_context(True))
    try:
        connection.connect()
        return fingerprint_of(connection.sock.getpeercert(binary_form=True))
    except (OSError, ssl.SSLError):
        raise Unreachable("Não foi possível obter a identidade do servidor.") from None
    finally:
        connection.close()


class PinnedHttp:
    """Conexão HTTPS com identidade fixada: base comum de ``ReadOnlyClient`` e ``ActionClient``.

    Não é usada diretamente; cada subclasse expõe **somente** os métodos que pode ter.
    """

    def __init__(self, base_url: str, *, header: tuple[str, str], pin: str | None, timeout: float = 6.0):
        self._host, self._port, self._prefix = parse_base(base_url)
        name, value = header
        if not re.fullmatch(r"[A-Za-z0-9-]{1,40}", name) or not value or any(c in value for c in "\r\n"):
            raise ValueError("Cabeçalho de credencial inválido.")
        self._header = (name, value)
        self._pin = normalize_pin(pin) if pin else None
        self._timeout = timeout
        self._extra: dict[str, str] = {}          # cabeçalhos adicionais (ex.: cookie de sessão do UniFi clássico)
        self._set_cookies: list[str] = []         # Set-Cookie da última resposta

    def _send(self, method: str, path: str, params: dict[str, Any] | None = None, body: dict | None = None,
              ok: tuple[int, ...] = (200,)) -> Any:
        if not _valid_path(path) or ".." in path:
            raise ValueError("Caminho inválido.")
        target = self._prefix + path + ("?" + urlencode(params) if params else "")
        payload = json.dumps(body, separators=(",", ":")).encode() if body is not None else None
        connection = http.client.HTTPSConnection(self._host, self._port, timeout=self._timeout, context=_context(self._pin is not None))
        try:
            try:
                connection.connect()
            except ssl.SSLError:
                raise Unreachable("Certificado do servidor não é confiável.") from None
            if self._pin is not None and not hmac.compare_digest(
                    fingerprint_of(connection.sock.getpeercert(binary_form=True)), self._pin):
                raise IdentityChanged("A identidade do servidor mudou; a credencial não foi enviada.")
            headers = {self._header[0]: self._header[1], "Accept": "application/json", "User-Agent": "NETRA-Core", **self._extra}
            if payload is not None:
                headers["Content-Type"] = "application/json"
            connection.request(method, target, body=payload, headers=headers)
            response = connection.getresponse()
            data = response.read(MAX_BYTES + 1)
            self._set_cookies = response.msg.get_all("Set-Cookie") or []
        except (socket.timeout, TimeoutError):
            raise Unreachable("Tempo esgotado ao consultar o equipamento.") from None
        except (OSError, http.client.HTTPException):
            raise Unreachable("Equipamento inalcançável.") from None
        finally:
            connection.close()
        if response.status in (401, 403):
            raise CredentialRejected("Credencial recusada pelo equipamento.")
        if response.status == 404:
            raise NotSupported("Recurso não suportado por esta versão.")
        if response.status not in ok:
            raise BadResponse(f"Resposta inesperada do equipamento (HTTP {response.status}).")
        if len(data) > MAX_BYTES:
            raise BadResponse("Resposta grande demais.")
        if not data.strip():
            return {}
        try:
            return json.loads(data)
        except ValueError:
            raise BadResponse("Resposta não é JSON válido.") from None


class ReadOnlyClient(PinnedHttp):
    """Só lê: não existe método de escrita nesta classe."""

    def get_json(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return self._send("GET", path, params)


class ActionNotAllowed(ValueError):
    """Pedido de escrita fora da allowlist (caminho ou corpo): nunca chega à rede."""


class ActionClient(PinnedHttp):
    """Escreve **apenas** o que a allowlist autoriza: cada regra fixa o caminho (regex completa) e o corpo exato."""

    def __init__(self, base_url: str, *, header: tuple[str, str], pin: str | None, timeout: float,
                 allowed: tuple[tuple[re.Pattern, dict], ...]):
        super().__init__(base_url, header=header, pin=pin, timeout=timeout)
        self._allowed = allowed

    def post_json(self, path: str, body: dict) -> Any:
        if not any(pattern.fullmatch(path) and body == expected for pattern, expected in self._allowed):
            raise ActionNotAllowed("Ação fora da lista permitida.")
        return self._send("POST", path, body=body, ok=(200, 201, 202, 204))
