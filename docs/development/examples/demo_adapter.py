"""Exemplo completo e TESTADO de integração (sistema fictício "Demo Switch"): copie, renomeie e adapte.

Ele mostra o mínimo que um contribuidor escreve para ensinar o Core a **ler** um sistema novo:

1. um cliente somente leitura com a credencial do sistema (aqui, cabeçalho ``Authorization: Bearer``);
2. um adaptador com ``detect()`` (versão) e ``overview()`` (resumo seguro, sem MAC nem segredo);
3. ``summarize`` (notas ao conectar) e ``report`` (relatório de compatibilidade: só nomes de campos);
4. o registro (``register``). O Core cuida do resto: cofre cifrado, identidade fixada por chave pública, cache,
   isolamento de falhas, Central, terminal e relatório.

Para virar uma integração real, mova o arquivo para ``server/app/integrations/contrib/`` (ele é carregado na partida) e
use ``kind`` próprio. Veja ``docs/development/ADAPTERS.md``. Este exemplo é carregado pelos testes do repositório
(``server/tests/test_integration_registry.py``) contra um servidor HTTPS falso com dados sintéticos.
"""

from typing import Any

from app.integrations.errors import BadResponse
from app.integrations.http import ReadOnlyClient
from app.integrations.registry import IntegrationSpec, register
from app.integrations.report import probe

KIND = "demo"


def make_client(entry, timeout: float) -> ReadOnlyClient:
    """Cliente que só faz GET e confere a identidade (chave pública) do servidor antes de enviar a credencial."""
    return ReadOnlyClient(entry.url, header=("Authorization", f"Bearer {entry.secret}"), pin=entry.pin, timeout=timeout)


class DemoAdapter:
    def __init__(self, client: ReadOnlyClient):
        self._client = client

    def _get(self, path: str) -> Any:
        body = self._client.get_json(path)
        if not isinstance(body, dict):
            raise BadResponse("Resposta fora do formato esperado.")   # ✔ falha clara; nunca inventa valores
        return body

    def detect(self) -> str | None:
        version = self._get("/v1/status").get("version")
        return version[:40] if isinstance(version, str) else None

    def overview(self) -> dict:
        status = self._get("/v1/status")
        ports = self._get("/v1/ports").get("ports", [])
        rows = [p for p in ports if isinstance(p, dict)][:200]
        return {
            "uptime_seconds": status.get("uptime") if isinstance(status.get("uptime"), (int, float)) else None,   # ✔ ausente vira None
            "ports_total": len(rows),
            "ports_up": sum(1 for p in rows if p.get("link") == "up"),
            # ✔ minimização: nome e estado, nunca MAC nem endereços de clientes
            "ports": [{"name": str(p.get("name", ""))[:40], "state": "up" if p.get("link") == "up" else "down"} for p in rows],
        }


def summarize(adapter: DemoAdapter, overview: dict) -> list[str]:
    """Notas mostradas ao conectar: só contagens."""
    return [f"portas: {overview['ports_total']}", f"portas ativas: {overview['ports_up']}"]


def report(client: ReadOnlyClient, entry) -> list[dict]:
    """Relatório de compatibilidade: ``probe`` devolve só o formato (nomes de campos), nunca valores."""
    return [probe(client, "/v1/status"), probe(client, "/v1/ports")]


register(IntegrationSpec(KIND, "Demo Switch", make_client=make_client, make_adapter=lambda client, entry: DemoAdapter(client),
                         summarize=summarize, report=report, description="Exemplo didático (não é um produto real)."))
