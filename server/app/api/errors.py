"""Envelope de erro único da API.

Toda falha responde no formato `{"error": {...}}` com código estável, mensagem
segura e `trace_id`. Nunca expõe stack trace, caminho interno, token ou payload.
"""

from __future__ import annotations

from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import get_logger, trace_id_var

logger = get_logger("netra.error")

_STATUS_CODES = {
    400: ("invalid_request", "Requisição inválida."),
    401: ("unauthorized", "Autenticação necessária."),
    403: ("forbidden", "Permissão insuficiente."),
    404: ("not_found", "Recurso não encontrado."),
    405: ("method_not_allowed", "Método não permitido."),
    409: ("conflict", "Conflito de estado."),
    422: ("validation_error", "Dados inválidos."),
    429: ("rate_limited", "Muitas tentativas. Tente novamente depois."),
    500: ("internal_error", "Erro interno."),
}


class ApiError(Exception):
    """Erro de aplicação com código estável e detalhes não sensíveis."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or {}


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details or {},
                "trace_id": trace_id_var.get(),
            }
        },
    )


async def api_error_handler(_request: Request, exc: ApiError) -> JSONResponse:
    return error_response(exc.status_code, exc.code, exc.message, exc.details)


async def http_exception_handler(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    code, message = _STATUS_CODES.get(exc.status_code, ("http_error", "Requisição não concluída."))
    response = error_response(exc.status_code, code, message)
    for header in ("allow", "www-authenticate", "retry-after"):
        if exc.headers:
            for name, value in exc.headers.items():
                if name.lower() == header:
                    response.headers[name] = value
    return response


async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    fields = []
    for problem in exc.errors():
        location = [str(part) for part in problem.get("loc", ()) if part not in {"body", "query", "path"}]
        fields.append({"field": ".".join(location) or "request", "message": "Valor inválido."})
    return error_response(422, "validation_error", "Dados inválidos.", {"fields": fields[:10]})


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception(
        "unhandled error",
        extra={"event": "error", "method": request.method, "path": request.url.path},
    )
    response = error_response(500, "internal_error", "Erro interno.")
    response.headers["X-Trace-Id"] = trace_id_var.get()
    return response
