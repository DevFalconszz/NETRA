"""Integrações que acompanham o NETRA: pfSense (API REST pfrest) e UniFi Network (Integration API ou conta local)."""

from app.integrations.http import ReadOnlyClient
from app.integrations.pfsense import PfSenseAdapter
from app.integrations.registry import IntegrationSpec, register
from app.integrations.report import probe
from app.integrations.unifi_classic import make_client as make_unifi_client
from app.integrations.unifi_classic import make_unifi


def _pfsense_client(entry, timeout: float):
    return ReadOnlyClient(entry.url, header=("X-API-Key", entry.secret), pin=entry.pin, timeout=timeout)


def _pfsense_summary(adapter, overview: dict) -> list[str]:
    return [f"gateways: {len(overview['gateways'])}", f"interfaces: {len(overview['interfaces'])}", f"serviços: {len(overview['services'])}"]


def _pfsense_report(client, entry) -> list[dict]:
    return [probe(client, path, unwrap=True) for path in ("/api/v2/system/version", "/api/v2/status/system", "/api/v2/status/gateways",
                                                          "/api/v2/status/interfaces", "/api/v2/status/services")]


def _unifi_summary(adapter, overview: dict) -> list[str]:
    mode = "conta local somente leitura" if adapter.base == "classic" else "chave de API"
    return [f"acesso: {mode}", f"base da API: {adapter.base}", f"site: {overview['site']['name']}",
            f"dispositivos: {overview['devices_total']}", f"clientes: {overview['clients']['total']}"]


def _unifi_report(client, entry) -> list[dict]:
    rows: list[dict] = []
    if entry.options.get("auth") == "classic":
        sites = client.get_json("/api/self/sites")
        rows.append(probe(client, "/api/self/sites"))
        short = next((s.get("name") for s in sites.get("data", []) if isinstance(s, dict) and isinstance(s.get("name"), str)), None)
        if short and short.replace("-", "").replace("_", "").isalnum():
            rows += [probe(client, f"/api/s/{short}/{leaf}") for leaf in ("stat/sysinfo", "stat/device", "stat/sta", "stat/health")]
        return rows
    base = None
    for candidate in ("/proxy/network/integration", "/integration"):
        row = probe(client, candidate + "/v1/info")
        rows.append(row)
        if row["result"] == "ok":
            base = candidate
            break
    if base:
        sites = client.get_json(base + "/v1/sites")
        rows.append(probe(client, base + "/v1/sites"))
        site_id = next((s.get("id") for s in sites.get("data", []) if isinstance(s, dict) and isinstance(s.get("id"), str)), None)
        if site_id:
            rows += [probe(client, f"{base}/v1/sites/{site_id}/devices"), probe(client, f"{base}/v1/sites/{site_id}/clients")]
            devices = client.get_json(f"{base}/v1/sites/{site_id}/devices")
            first = next((d.get("id") for d in devices.get("data", []) if isinstance(d, dict) and isinstance(d.get("id"), str)), None)
            if first:
                rows.append(probe(client, f"{base}/v1/sites/{site_id}/devices/{first}/statistics/latest"))
    return rows


register(IntegrationSpec("unifi", "UniFi Network", make_client=make_unifi_client, make_adapter=lambda client, entry: make_unifi(client, entry),
                         summarize=_unifi_summary, report=_unifi_report, clients=True, local_account=True, actions=True, core_api=True,
                         description="Integration API oficial (chave) ou conta local somente leitura (controlador sem chave de API)."))
register(IntegrationSpec("pfsense", "pfSense", make_client=_pfsense_client, make_adapter=lambda client, entry: PfSenseAdapter(client),
                         summarize=_pfsense_summary, report=_pfsense_report, actions=True, core_api=True,
                         description="API REST do pacote pfrest v2 (chave de API somente leitura)."))
