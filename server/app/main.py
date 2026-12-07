"""Aplicação FastAPI do NETRA Core.

Estado atual: esqueleto do MVP. Apenas saúde e documentação OpenAPI estão
implementadas; inventário, métricas, incidentes e autenticação são planejados.
"""

from fastapi import FastAPI

from app.api.health import router as health_router
from app.core.config import get_settings

settings = get_settings()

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

app.include_router(health_router, prefix=settings.api_prefix)


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    """Ponto de entrada mínimo, sem expor detalhe interno."""
    return {
        "name": "NETRA Core API",
        "version": settings.version,
        "docs": f"{settings.api_prefix}/docs",
    }
