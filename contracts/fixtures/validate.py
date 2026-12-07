#!/usr/bin/env python3
"""Valida o dataset sintético do MVP usando apenas a biblioteca padrão.

Uso (da raiz do repositório):

    python3 contracts/fixtures/validate.py

Sai com código 1 se houver inconsistência. Não depende de FastAPI nem de banco.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "mvp"
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
SYNTHETIC_PREFIXES = ("192.0.2.", "2001:db8:")

METRIC_RULES = {
    "cpu": ("percent", 0, 100),
    "memory": ("percent", 0, 100),
    "uptime": ("seconds", 0, None),
    "latency": ("milliseconds", 0, None),
    "packet_loss": ("percent", 0, 100),
}


def load(name: str):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def check(condition: bool, message: str, errors: list[str]) -> None:
    if not condition:
        errors.append(message)


def is_uuid(value: object) -> bool:
    return isinstance(value, str) and bool(UUID_RE.match(value))


def is_utc_timestamp(value: object) -> bool:
    if not isinstance(value, str) or not value.endswith("Z"):
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def main() -> int:
    errors: list[str] = []
    manifest = load("manifest.json")
    sites = load("sites.json")
    assets = load("assets.json")
    interfaces = load("interfaces.json")
    services = load("services.json")
    metrics = load("metric-samples.json")
    incidents = load("incidents.json")
    users = load("users.json")

    check(manifest.get("synthetic") is True, "manifest.synthetic deve ser true", errors)

    site_ids = {site["id"] for site in sites}
    asset_ids = {asset["id"] for asset in assets}
    incident_ids = {incident["id"] for incident in incidents}
    user_ids = {user["id"] for user in users}

    for collection_name, collection in (
        ("sites", sites),
        ("assets", assets),
        ("interfaces", interfaces),
        ("services", services),
        ("metric-samples", metrics),
        ("incidents", incidents),
        ("users", users),
    ):
        ids = [item["id"] for item in collection]
        check(len(ids) == len(set(ids)), f"{collection_name}: IDs duplicados", errors)
        for item_id in ids:
            check(is_uuid(item_id), f"{collection_name}: ID inválido {item_id}", errors)

    for site in sites:
        check(is_utc_timestamp(site["created_at"]), f"site {site['id']}: created_at inválido", errors)

    for asset in assets:
        check(asset["site_id"] in site_ids, f"asset {asset['id']}: site inexistente", errors)
        check(asset["source"] == "mock", f"asset {asset['id']}: source deveria ser mock", errors)
        check(is_utc_timestamp(asset["updated_at"]), f"asset {asset['id']}: updated_at inválido", errors)

    for interface in interfaces:
        check(interface["asset_id"] in asset_ids, f"interface {interface['id']}: asset inexistente", errors)
        if interface.get("ip_address"):
            check(
                interface["ip_address"].startswith(SYNTHETIC_PREFIXES),
                f"interface {interface['id']}: IP não sintético",
                errors,
            )

    for service in services:
        check(service["asset_id"] in asset_ids, f"service {service['id']}: asset inexistente", errors)
        if service.get("port") is not None:
            check(0 <= service["port"] <= 65535, f"service {service['id']}: porta inválida", errors)

    for sample in metrics:
        check(sample["asset_id"] in asset_ids, f"métrica {sample['id']}: asset inexistente", errors)
        rule = METRIC_RULES.get(sample["metric"])
        check(rule is not None, f"métrica {sample['id']}: nome desconhecido", errors)
        if rule:
            unit, minimum, maximum = rule
            check(sample["unit"] == unit, f"métrica {sample['id']}: unidade incorreta", errors)
            check(sample["value"] >= minimum, f"métrica {sample['id']}: valor abaixo do mínimo", errors)
            if maximum is not None:
                check(sample["value"] <= maximum, f"métrica {sample['id']}: valor acima do máximo", errors)
        check(is_utc_timestamp(sample["captured_at"]), f"métrica {sample['id']}: captured_at inválido", errors)

    for incident in incidents:
        check(incident["site_id"] in site_ids, f"incidente {incident['id']}: site inexistente", errors)
        if incident.get("asset_id"):
            check(incident["asset_id"] in asset_ids, f"incidente {incident['id']}: asset inexistente", errors)
        check(
            incident["status"] in {"open", "acknowledged", "resolved"},
            f"incidente {incident['id']}: status inválido",
            errors,
        )
        for event in incident.get("events", []):
            check(event["incident_id"] == incident["id"], f"evento {event['id']}: incidente divergente", errors)
            check(event["incident_id"] in incident_ids, f"evento {event['id']}: incidente inexistente", errors)
            if event.get("actor_id"):
                check(event["actor_id"] in user_ids, f"evento {event['id']}: ator inexistente", errors)
            check(is_utc_timestamp(event["created_at"]), f"evento {event['id']}: created_at inválido", errors)

    usernames = [user["username"] for user in users]
    check(len(usernames) == len(set(usernames)), "users: usernames duplicados", errors)
    for user in users:
        check(user["role"] in {"admin", "viewer"}, f"user {user['id']}: role inválida", errors)
        check(is_utc_timestamp(user["created_at"]), f"user {user['id']}: created_at inválido", errors)

    for scenario, expected in manifest.get("scenarios", {}).items():
        for asset_id in expected:
            asset = next((item for item in assets if item["id"] == asset_id), None)
            check(asset is not None, f"cenário {scenario}: asset {asset_id} ausente", errors)
            if asset:
                check(
                    asset["status"] == scenario,
                    f"cenário {scenario}: asset {asset_id} tem status {asset['status']}",
                    errors,
                )

    if errors:
        print("FIXTURES INVÁLIDAS:")
        for error in errors:
            print(f"- {error}")
        return 1

    print(
        "fixtures ok:",
        f"{len(sites)} sites,",
        f"{len(assets)} ativos,",
        f"{len(interfaces)} interfaces,",
        f"{len(services)} serviços,",
        f"{len(metrics)} amostras,",
        f"{len(incidents)} incidentes,",
        f"{len(users)} usuários.",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
