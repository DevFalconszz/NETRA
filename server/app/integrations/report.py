"""Relatório de compatibilidade: só NOMES de campos e estados, nunca valores, endereços ou credenciais."""

from app.integrations.errors import IntegrationError


def shape(value) -> dict:
    if isinstance(value, dict):
        return {"type": "object", "keys": sorted(str(k) for k in value)[:60]}
    if isinstance(value, list):
        first = value[0] if value and isinstance(value[0], dict) else None
        return {"type": "list", "count": len(value), "item_keys": sorted(str(k) for k in first)[:60] if first else []}
    return {"type": type(value).__name__}


def probe(client, path: str, unwrap: bool = False) -> dict:
    """Lê ``path`` com o cliente somente leitura e devolve só o formato da resposta."""
    try:
        body = client.get_json(path)
    except IntegrationError as error:
        return {"path": path, "result": error.state}
    except ValueError:
        return {"path": path, "result": "invalid_path"}
    envelope = None
    if unwrap and isinstance(body, dict) and "data" in body:
        envelope = sorted(str(k) for k in body)[:20]
        body = body["data"]
    if isinstance(body, dict) and isinstance(body.get("data"), list):   # página da API do UniFi
        wrapper = sorted(str(k) for k in body)[:20]
        result = shape(body["data"])
        result["page_keys"] = wrapper
        return {"path": path, "result": "ok", "shape": result}
    result = {"path": path, "result": "ok", "shape": shape(body)}
    if envelope:
        result["envelope_keys"] = envelope
    return result
