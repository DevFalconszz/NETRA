from fastapi import Query
from fastapi.testclient import TestClient

from app.api.errors import ApiError
from app.main import app

client = TestClient(app)
crash_client = TestClient(app, raise_server_exceptions=False)


@app.get("/__test/validation", include_in_schema=False)
def _validation(limit: int = Query(1, ge=1)) -> dict[str, int]:
    return {"limit": limit}


@app.get("/__test/api-error", include_in_schema=False)
def _api_error() -> None:
    raise ApiError(409, "invalid_transition", "Transição não permitida.", {"from": "resolved"})


@app.get("/__test/crash", include_in_schema=False)
def _crash() -> None:
    raise RuntimeError("segredo interno que não pode vazar")


def _envelope(response) -> dict:
    body = response.json()
    assert set(body) == {"error"}
    assert set(body["error"]) == {"code", "message", "details", "trace_id"}
    assert response.headers["content-type"].startswith("application/json")
    assert response.headers["x-trace-id"] == body["error"]["trace_id"]
    return body["error"]


def test_unknown_route_uses_envelope() -> None:
    response = client.get("/api/v1/rota-inexistente", headers={"X-Request-ID": "erro-404"})
    assert response.status_code == 404
    error = _envelope(response)
    assert error["code"] == "not_found"
    assert error["trace_id"] == "erro-404"
    assert error["details"] == {}
    assert "not found" not in response.text.lower()


def test_method_not_allowed_uses_envelope() -> None:
    response = client.post("/api/v1/health")
    assert response.status_code == 405
    assert _envelope(response)["code"] == "method_not_allowed"


def test_validation_error_lists_safe_fields() -> None:
    response = client.get("/__test/validation?limit=0")
    assert response.status_code == 422
    error = _envelope(response)
    assert error["code"] == "validation_error"
    assert error["details"]["fields"][0]["field"] == "limit"


def test_api_error_preserves_code_and_details() -> None:
    response = client.get("/__test/api-error")
    assert response.status_code == 409
    error = _envelope(response)
    assert error["code"] == "invalid_transition"
    assert error["details"] == {"from": "resolved"}


def test_unhandled_error_does_not_leak_internals() -> None:
    response = crash_client.get("/__test/crash")
    assert response.status_code == 500
    body = response.text
    error = _envelope(response)
    assert error["code"] == "internal_error"
    assert "segredo interno" not in body
    assert "traceback" not in body.lower()
