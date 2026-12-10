#!/usr/bin/env python3
"""Experimento reproduzível de geração Kotlin; não publica nem compila SDK."""

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATOR_SHA256 = "33e7dfa7a1f04d58405ee12ae19e2c6fc2a91497cf2e56fa68f1875a95cbf220"
PACKAGE = Path("src/main/kotlin/dev/netra/contractprobe")


def inspect_generated(output: Path) -> dict:
    """Inspeciona evidências estáticas; não afirma compilação ou segurança."""
    base = output / PACKAGE
    apis = sorted((base / "apis").glob("*.kt"))
    if not apis:
        raise ValueError("Nenhuma API Kotlin foi gerada.")
    annotations = []
    for path in apis:
        annotations.extend(re.findall(r'@(GET|POST|PATCH|PUT|DELETE)\("([^\"]+)"\)', path.read_text()))
    client = (base / "infrastructure/ApiClient.kt").read_text()
    bearer = (base / "auth/HttpBearerAuth.kt").read_text()
    token = (base / "models/TokenPair.kt").read_text()
    return {
        "api_files": len(apis),
        "operations": len(annotations),
        "planned_patch_generated": ("PATCH", "incidents/{incident_id}") in annotations,
        "body_logging_configured": "HttpLoggingInterceptor.Level.BODY" in client,
        "bearer_interceptor_generated": "Authorization" in bearer and "bearerToken" in bearer,
        "token_pair_is_data_class": "data class TokenPair" in token,
    }


def evaluate(jar: Path) -> dict:
    if hashlib.sha256(jar.read_bytes()).hexdigest() != GENERATOR_SHA256:
        raise ValueError("SHA-256 do gerador não corresponde à versão avaliada.")
    with tempfile.TemporaryDirectory(prefix="netra-codegen-") as directory:
        out = Path(directory) / "out"
        command = ["java", "-jar", str(jar.resolve()), "generate", "-i", str(ROOT / "contracts/openapi.yaml"),
                   "-g", "kotlin", "--library", "jvm-retrofit2",
                   "--additional-properties=packageName=dev.netra.contractprobe,serializationLibrary=moshi",
                   "--global-property", "apiTests=false,modelTests=false,apiDocs=false,modelDocs=false",
                   "-o", str(out)]
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL, timeout=120)
        return inspect_generated(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("generator_jar", type=Path, help="JAR OpenAPI Generator 7.12.0 verificado")
    args = parser.parse_args()
    try:
        result = evaluate(args.generator_jar)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Avaliação não concluída: {type(exc).__name__}.\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    print("Inspeção estática: compilação, Android e segurança não foram validados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
