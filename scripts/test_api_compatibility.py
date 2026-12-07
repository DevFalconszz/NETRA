"""Testa o verificador externo contra mudanças sintéticas do contrato real."""

import copy
import os
from pathlib import Path
import subprocess
import tempfile

import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "contracts" / "openapi.yaml"
OASDIFF = os.environ.get("OASDIFF_BIN", "oasdiff")


def main() -> None:
    original = yaml.safe_load(SPEC.read_text(encoding="utf-8"))
    cases = []
    same = copy.deepcopy(original)
    cases.append(("sem alteração", same, True))
    addition = copy.deepcopy(original)
    addition["paths"]["/health"]["get"]["summary"] = "Novo resumo documental"
    cases.append(("alteração documental", addition, True))
    removed = copy.deepcopy(original)
    del removed["paths"]["/health"]
    cases.append(("endpoint removido", removed, False))
    required = copy.deepcopy(original)
    schema = required["components"]["schemas"]["LoginRequest"]
    schema["properties"]["extra"] = {"type": "string"}
    schema["required"].append("extra")
    cases.append(("campo obrigatório novo", required, False))
    enum = copy.deepcopy(original)
    enum["components"]["schemas"]["AssetStatus"]["enum"].append("new_status")
    cases.append(("novo enum em resposta", enum, False))
    with tempfile.TemporaryDirectory() as directory:
        for index, (label, changed, expected) in enumerate(cases):
            target = Path(directory) / f"{index}.yaml"
            target.write_text(yaml.safe_dump(changed, allow_unicode=True), encoding="utf-8")
            result = subprocess.run(
                [OASDIFF, "breaking", str(SPEC), str(target), "--allow-external-refs=false", "--fail-on", "WARN"],
                text=True, capture_output=True, check=False,
            )
            if (result.returncode == 0) != expected or result.returncode not in (0, 1):
                raise RuntimeError(f"{label}: resultado inesperado {result.returncode}\n{result.stdout}\n{result.stderr}")
            print(f"OK: {label}")


if __name__ == "__main__":
    main()
