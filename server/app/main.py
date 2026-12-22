"""Aplicação FastAPI do NETRA Core.

Estado atual: esqueleto do MVP. Saúde, schema versionado e logging estruturado
estão implementados; autenticação, inventário, métricas, incidentes e auditoria são experimentais.
"""

import re
import secrets
import time

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.actions import router as actions_router
from app.api.assets import router as assets_router
from app.api.audit import router as audit_router
from app.api.auth import router as auth_router
from app.api.errors import (
    ApiError,
    api_error_handler,
    error_response,
    http_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from app.api.health import router as health_router
from app.api.incidents import router as incidents_router
from app.api.integrations import router as integrations_router
from app.api.metrics import router as metrics_router
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger, trace_id_var

settings = get_settings()
configure_logging(settings.log_level)

logger = get_logger("netra.access")

_TRACE_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")

app = FastAPI(
    title="NETRA Core API",
    version=settings.version,
    description=(
        "API do NETRA Core. MVP somente leitura, com dados sintéticos. "
        "Estado: esqueleto em implementação — não usar em produção."
    ),
    docs_url=f"{settings.api_prefix}/docs",
    redoc_url=None,
    openapi_url=f"{settings.api_prefix}/openapi.json",
)
# O contrato versionado é OpenAPI 3.0.3; alinhamos o gerador a ele (CON-09).
app.openapi_version = "3.0.3"

app.include_router(health_router, prefix=settings.api_prefix)
app.include_router(auth_router, prefix=settings.api_prefix)
app.include_router(assets_router, prefix=settings.api_prefix)
app.include_router(metrics_router, prefix=settings.api_prefix)
app.include_router(incidents_router, prefix=settings.api_prefix)
app.include_router(audit_router, prefix=settings.api_prefix)
app.include_router(integrations_router, prefix=settings.api_prefix)
app.include_router(actions_router, prefix=settings.api_prefix)
app.add_exception_handler(ApiError, api_error_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    """Cabeçalhos defensivos em toda resposta (SEC-06). HSTS só quando a requisição chegou por HTTPS.

    Atrás de um proxy que termina TLS, o Core vê HTTP: o HSTS deve ser definido pelo proxy (ADR 0006).
    A página interativa de documentação carrega recursos externos e por isso fica sem CSP restritiva.
    """
    response = await call_next(request)
    headers = response.headers
    headers.setdefault("X-Content-Type-Options", "nosniff")
    headers.setdefault("Referrer-Policy", "no-referrer")
    headers.setdefault("X-Frame-Options", "DENY")
    headers.setdefault("Cache-Control", "no-store")
    headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if request.url.path != f"{settings.api_prefix}/docs":
        headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
    if request.url.scheme == "https":
        headers.setdefault("Strict-Transport-Security", "max-age=31536000")
    return response


@app.middleware("http")
async def trace_id_middleware(request: Request, call_next):
    """Propaga um `trace_id` seguro e registra a requisição sem dados sensíveis."""
    incoming = request.headers.get("X-Request-ID", "")
    trace_id = incoming if _TRACE_ID_PATTERN.fullmatch(incoming) else secrets.token_hex(8)
    token = trace_id_var.set(trace_id)
    started = time.perf_counter()
    path = request.url.path

    try:
        response = await call_next(request)
    except Exception:
        logger.exception(
            "request failed",
            extra={
                "event": "request",
                "method": request.method,
                "path": path,
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            },
        )
        response = error_response(500, "internal_error", "Erro interno.")
        response.headers["X-Trace-Id"] = trace_id
        return response
    else:
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.info(
            "request completed",
            extra={
                "event": "request",
                "method": request.method,
                "path": path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        response.headers["X-Trace-Id"] = trace_id
        return response
    finally:
        trace_id_var.reset(token)


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    """Ponto de entrada mínimo, sem expor detalhe interno."""
    return {
        "name": "NETRA Core API",
        "version": settings.version,
        "docs": f"{settings.api_prefix}/docs",
    }
