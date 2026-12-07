#!/usr/bin/env python3
"""Valida contrato, exemplos, fixtures e paridade com a implementação.

Uso (da raiz do repositório, com as dependências de `server[dev]`):

    .venv/bin/python scripts/check_contracts.py

Falha com código 1 em qualquer inconsistência. Operações do contrato ainda não
implementadas são reportadas como pendentes, não como erro — o MVP está em curso.
"""

from __future__ import annotations

import copy
import json
import logging
import sys
import warnings
from pathlib import Path
from typing import Any

import yaml

warnings.filterwarnings("ignore", message=".*RefResolver is deprecated.*")
from jsonschema import Draft7Validator, FormatChecker  # noqa: E402
from jsonschema.validators import RefResolver  # noqa: E402
from openapi_spec_validator import validate as validate_openapi  # noqa: E402

logging.getLogger("httpx").setLevel(logging.WARNING)

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "contracts" / "openapi.yaml"
FIXTURES = ROOT / "contracts" / "fixtures" / "mvp"

errors: list[str] = []


def fail(message: str) -> None:
    errors.append(message)


def resolve_pointer(spec: dict[str, Any], ref: str) -> Any:
    if not ref.startswith("#/"):
        raise ValueError(f"referência externa não suportada: {ref}")
    node: Any = spec
    for part in ref[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        node = node[part]
    return node


def collect_refs(node: Any, found: list[str]) -> None:
    if isinstance(node, dict):
        if "$ref" in node:
            found.append(node["$ref"])
        for value in node.values():
            collect_refs(value, found)
    elif isinstance(node, list):
        for value in node:
            collect_refs(value, found)


def relax_nullable(node: Any) -> None:
    """Converte `nullable` (OpenAPI 3.0) para JSON Schema draft-07."""
    if isinstance(node, dict):
        if node.get("nullable") is True and "type" in node:
            current = node["type"]
            node["type"] = [current, "null"] if isinstance(current, str) else [*current, "null"]
        node.pop("nullable", None)
        for value in node.values():
            relax_nullable(value)
    elif isinstance(node, list):
        for value in node:
            relax_nullable(value)


def validate_instance(label: str, schema: dict[str, Any], instance: Any, resolver: RefResolver) -> int:
    validator = Draft7Validator(schema, resolver=resolver, format_checker=FormatChecker())
    problems = sorted(validator.iter_errors(instance), key=lambda error: list(error.path))
    for problem in problems:
        location = "/".join(str(part) for part in problem.path) or "<raiz>"
        fail(f"{label}: {location}: {problem.message}")
    return 1


def iter_examples(spec: dict[str, Any]):
    for path, item in spec["paths"].items():
        for method, operation in item.items():
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            body = operation.get("requestBody")
            if body:
                body = resolve_pointer(spec, body["$ref"]) if "$ref" in body else body
                for media_type, media in body.get("content", {}).items():
                    if "example" in media:
                        yield f"{method.upper()} {path} request/{media_type}", media["schema"], media["example"]
            for status_code, response in operation.get("responses", {}).items():
                response = resolve_pointer(spec, response["$ref"]) if "$ref" in response else response
                for media_type, media in response.get("content", {}).items():
                    if "example" in media:
                        yield f"{method.upper()} {path} {status_code}/{media_type}", media["schema"], media["example"]


def main() -> int:
    spec = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))

    try:
        validate_openapi(spec)
    except Exception as exc:  # noqa: BLE001 - queremos a mensagem do validador
        fail(f"OpenAPI inválido: {exc}")

    refs: list[str] = []
    collect_refs(spec, refs)
    for ref in sorted(set(refs)):
        try:
            resolve_pointer(spec, ref)
        except (KeyError, ValueError) as exc:
            fail(f"referência não resolvida {ref}: {exc}")

    operation_ids: list[str] = []
    for item in spec["paths"].values():
        for method, operation in item.items():
            if method in {"get", "post", "put", "patch", "delete"}:
                operation_ids.append(operation.get("operationId", ""))
    duplicates = {op for op in operation_ids if op and operation_ids.count(op) > 1}
    if duplicates:
        fail(f"operationIds duplicados: {sorted(duplicates)}")
    if any(not op for op in operation_ids):
        fail("operação sem operationId")

    relaxed = copy.deepcopy(spec)
    relax_nullable(relaxed)
    resolver = RefResolver.from_schema(relaxed)

    examples = 0
    for label, schema, example in iter_examples(relaxed):
        examples += validate_instance(label, schema, example, resolver)

    schemas = relaxed["components"]["schemas"]
    fixture_schemas = {
        "assets.json": "Asset",
        "interfaces.json": "Interface",
        "services.json": "Service",
        "metric-samples.json": "MetricSample",
        "incidents.json": "IncidentDetail",
    }
    fixture_count = 0
    for filename, schema_name in fixture_schemas.items():
        data = json.loads((FIXTURES / filename).read_text(encoding="utf-8"))
        for index, item in enumerate(data):
            examples += validate_instance(f"fixture {filename}[{index}]", schemas[schema_name], item, resolver)
            fixture_count += 1

    # Prefixo real da API declarado em `servers`.
    from urllib.parse import urlparse

    prefix = urlparse(spec["servers"][0]["url"]).path.rstrip("/")
    for path in spec["paths"]:
        if not path.startswith("/"):
            fail(f"path inválido: {path}")
    contract_operations = {
        (f"{prefix}{path}", method)
        for path, item in spec["paths"].items()
        for method in item
        if method in {"get", "post", "put", "patch", "delete"}
    }

    sys.path.insert(0, str(ROOT / "server"))
    from fastapi.testclient import TestClient  # import tardio: depende de server/

    from app.main import app  # noqa: PLC0415

    client = TestClient(app)
    response = client.get(f"{prefix}/openapi.json")
    if response.status_code != 200:
        fail(f"implementação não expõe OpenAPI: HTTP {response.status_code}")
        served: dict[str, Any] = {}
    else:
        served = response.json()

    if served:
        if served.get("openapi") != spec.get("openapi"):
            fail(f"versão OpenAPI divergente: contrato {spec.get('openapi')} × implementação {served.get('openapi')}")

        implemented = 0
        for path, item in served.get("paths", {}).items():
            for method, operation in item.items():
                if method not in {"get", "post", "put", "patch", "delete"}:
                    continue
                if (path, method) not in contract_operations:
                    fail(f"implementação expõe rota fora do contrato: {method.upper()} {path}")
                    continue
                implemented += 1
                contract_statuses = set(spec["paths"][path[len(prefix) :]][method]["responses"])
                served_statuses = set(operation.get("responses", {}))
                extra = served_statuses - contract_statuses
                if extra:
                    fail(f"{method.upper()} {path}: status não previstos no contrato: {sorted(extra)}")
    else:
        implemented = 0

    if errors:
        print("CONTRATO INVÁLIDO:")
        for error in errors:
            print(f"- {error}")
        return 1

    pending = len(contract_operations) - implemented
    print(f"openapi {spec['openapi']}: {len(spec['paths'])} paths, {len(operation_ids)} operações, {len(schemas)} schemas")
    print(f"exemplos e fixtures validados: {examples} ({fixture_count} itens de fixture)")
    print(f"implementação: {implemented} de {len(contract_operations)} operações; {pending} pendentes")
    print("contrato ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
