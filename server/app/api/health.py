"""Endpoints de saúde: liveness e readiness separados."""

from datetime import datetime, timezone

from fastapi import APIRouter, Response, status

from app.api.models import Health, Readiness
from app.core.config import get_settings

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=Health,
    summary="Saúde do processo",
    description="Retorna estado básico sem expor detalhe interno, segredo ou stack trace.",
)
def get_health() -> Health:
    """Liveness: o processo está vivo e consegue responder."""
    return Health(
        status="ok",
        version=get_settings().version,
        time=datetime.now(timezone.utc),
    )


@router.get(
    "/health/ready",
    response_model=Readiness,
    summary="Prontidão para receber tráfego",
    description=(
        "Verifica dependências essenciais. Enquanto o banco não estiver "
        "implementado (CORE-05), o serviço responde 503 de forma honesta."
    ),
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": Readiness,
            "description": "Dependência pendente ou indisponível.",
        }
    },
)
def get_readiness(response: Response) -> Readiness:
    """Readiness: dependências prontas para atender tráfego real."""
    checks: dict[str, str] = {"database": "pending"}
    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return Readiness(status="not_ready", checks=checks)
