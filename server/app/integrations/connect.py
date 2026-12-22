"""Conectar e testar uma integração (usado pelo CLI e pela Central de Comando)."""

from app.integrations.errors import IntegrationError
from app.integrations.http import ReadOnlyClient, normalize_pin, parse_base, probe_fingerprint
from app.integrations.pfsense import PfSenseAdapter
from app.integrations.unifi_classic import make_client, make_unifi
from app.integrations.vault import KINDS, CredentialVault, Entry

HEADERS = {"unifi": "X-API-KEY", "pfsense": "X-API-Key"}


def check(kind: str, entry: Entry, timeout: float) -> tuple[str | None, list[str]]:
    """Faz as leituras e devolve a versão e notas de contagem (sem valores sensíveis)."""
    client = make_client(entry, timeout)
    if kind == "unifi":
        adapter = make_unifi(client, entry)
        version = adapter.detect()
        overview = adapter.overview()
        return version, [f"acesso: {'conta local somente leitura' if adapter.base == 'classic' else 'chave de API'}", f"base da API: {adapter.base}", f"site: {overview['site']['name']}",
                         f"dispositivos: {overview['devices_total']}", f"clientes: {overview['clients']['total']}"]
    adapter = PfSenseAdapter(client)
    version = adapter.detect()
    overview = adapter.overview()
    return version, [f"gateways: {len(overview['gateways'])}", f"interfaces: {len(overview['interfaces'])}",
                     f"serviços: {len(overview['services'])}"]


def connect(vault: CredentialVault, kind: str, url: str, secret: str, *, confirmed_pin: str, site: str | None = None,
            timeout: float = 6.0, name: str | None = None, username: str | None = None) -> tuple[str | None, list[str]]:
    """Confere a identidade agora, testa a credencial e só então guarda.

    ``confirmed_pin`` é a impressão digital que o operador conferiu com o equipamento: se o servidor apresentar outra
    agora, nada é enviado nem salvo. Qualquer falha deixa o cofre intacto.
    """
    if kind not in KINDS:
        raise ValueError("Tipo de integração desconhecido.")
    parse_base(url)
    pin = normalize_pin(confirmed_pin)
    if probe_fingerprint(url, timeout) != pin:
        raise ValueError("A impressão digital apresentada pelo equipamento não confere com a confirmada.")
    options: dict = {"site": site} if site else {}
    if username:
        if kind != "unifi":
            raise ValueError("Conta local só se aplica ao UniFi.")
        options.update(auth="classic", username=username)
    entry = Entry(kind, url.rstrip("/"), pin, secret, options)
    version, notes = check(kind, entry, timeout)   # IntegrationError se a credencial/versão falhar: nada é salvo
    vault.put(name or kind, entry)
    return version, notes


# ---- relatório de compatibilidade: só NOMES de campos e estados, nunca valores ----
def _shape(value) -> dict:
    if isinstance(value, dict):
        return {"type": "object", "keys": sorted(str(k) for k in value)[:60]}
    if isinstance(value, list):
        first = value[0] if value and isinstance(value[0], dict) else None
        return {"type": "list", "count": len(value), "item_keys": sorted(str(k) for k in first)[:60] if first else []}
    return {"type": type(value).__name__}


def _probe(client: ReadOnlyClient, path: str, unwrap: bool = False) -> dict:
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
        shape = _shape(body["data"])
        shape["page_keys"] = wrapper
        return {"path": path, "result": "ok", "shape": shape}
    result = {"path": path, "result": "ok", "shape": _shape(body)}
    if envelope:
        result["envelope_keys"] = envelope
    return result


def compatibility_report(entry: Entry, kind: str, timeout: float = 6.0) -> dict:
    """Para colar na conversa com o desenvolvedor: mostra o que o equipamento respondeu, sem nenhum valor."""
    client = make_client(entry, timeout)
    rows: list[dict] = []
    if kind == "unifi" and entry.options.get("auth") == "classic":
        sites = client.get_json("/api/self/sites")
        rows.append(_probe(client, "/api/self/sites"))
        short = next((s.get("name") for s in sites.get("data", []) if isinstance(s, dict) and isinstance(s.get("name"), str)), None)
        if short and short.replace("-", "").replace("_", "").isalnum():
            for leaf in ("stat/sysinfo", "stat/device", "stat/sta", "stat/health"):
                rows.append(_probe(client, f"/api/s/{short}/{leaf}"))
    elif kind == "unifi":
        base = None
        for candidate in ("/proxy/network/integration", "/integration"):
            row = _probe(client, candidate + "/v1/info")
            rows.append(row)
            if row["result"] == "ok":
                base = candidate
                break
        if base:
            sites = client.get_json(base + "/v1/sites")
            rows.append(_probe(client, base + "/v1/sites"))
            site_id = next((s.get("id") for s in sites.get("data", []) if isinstance(s, dict) and isinstance(s.get("id"), str)), None)
            if site_id:
                rows.append(_probe(client, f"{base}/v1/sites/{site_id}/devices"))
                rows.append(_probe(client, f"{base}/v1/sites/{site_id}/clients"))
                devices = client.get_json(f"{base}/v1/sites/{site_id}/devices")
                first = next((d.get("id") for d in devices.get("data", []) if isinstance(d, dict) and isinstance(d.get("id"), str)), None)
                if first:
                    rows.append(_probe(client, f"{base}/v1/sites/{site_id}/devices/{first}/statistics/latest"))
    else:
        for path in ("/api/v2/system/version", "/api/v2/status/system", "/api/v2/status/gateways",
                     "/api/v2/status/interfaces", "/api/v2/status/services"):
            rows.append(_probe(client, path, unwrap=True))
    return {"kind": kind, "endpoints": rows,
            "note": "Somente nomes de campos e estados; nenhum valor, endereço ou credencial é incluído."}
