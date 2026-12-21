"""Falhas esperadas de integração. As mensagens nunca contêm credenciais, URLs completas ou corpos de resposta."""


class IntegrationError(Exception):
    state = "bad_response"


class Unreachable(IntegrationError):
    state = "unreachable"


class CredentialRejected(IntegrationError):
    state = "credential_rejected"


class IdentityChanged(IntegrationError):
    state = "identity_changed"


class NotSupported(IntegrationError):
    state = "unsupported_version"


class BadResponse(IntegrationError):
    state = "bad_response"
