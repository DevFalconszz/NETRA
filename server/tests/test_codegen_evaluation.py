import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "evaluate_codegen.py"
SPEC = importlib.util.spec_from_file_location("evaluate_codegen", SCRIPT)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


def test_inspects_generated_client_without_running_it(tmp_path):
    root = tmp_path / module.PACKAGE
    for child in ("apis", "infrastructure", "auth", "models"):
        (root / child).mkdir(parents=True, exist_ok=True)
    (root / "apis/IncidentsApi.kt").write_text('@GET("incidents")\n@PATCH("incidents/{incident_id}")')
    (root / "infrastructure/ApiClient.kt").write_text("HttpLoggingInterceptor.Level.BODY")
    (root / "auth/HttpBearerAuth.kt").write_text('"Authorization" bearerToken')
    (root / "models/TokenPair.kt").write_text("data class TokenPair")
    assert module.inspect_generated(tmp_path) == {
        "api_files": 1, "operations": 2, "planned_patch_generated": True,
        "body_logging_configured": True, "bearer_interceptor_generated": True,
        "token_pair_is_data_class": True,
    }


def test_rejects_unverified_jar_and_missing_output(tmp_path):
    jar = tmp_path / "generator.jar"
    jar.write_bytes(b"not-the-generator")
    with pytest.raises(ValueError, match="SHA-256"):
        module.evaluate(jar)
    with pytest.raises(ValueError, match="Nenhuma API"):
        module.inspect_generated(tmp_path)
