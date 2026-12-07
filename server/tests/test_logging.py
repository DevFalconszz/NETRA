import json
import logging
import re

from fastapi.testclient import TestClient

from app.core.logging import JsonFormatter, configure_logging, trace_id_var
from app.main import app

client = TestClient(app)


def test_response_has_generated_trace_id() -> None:
    response = client.get("/api/v1/health")
    trace_id = response.headers["x-trace-id"]
    assert re.fullmatch(r"[0-9a-f]{16}", trace_id)


def test_incoming_trace_id_is_reused() -> None:
    response = client.get("/api/v1/health", headers={"X-Request-ID": "req-123.abc"})
    assert response.headers["x-trace-id"] == "req-123.abc"


def test_invalid_trace_id_is_replaced() -> None:
    invalid = "invalido com espacos"
    response = client.get("/api/v1/health", headers={"X-Request-ID": invalid})
    trace_id = response.headers["x-trace-id"]
    assert trace_id != invalid
    assert re.fullmatch(r"[0-9a-f]{16}", trace_id)


def test_json_formatter_includes_trace_id_and_extras() -> None:
    token = trace_id_var.set("trace-teste")
    try:
        record = logging.LogRecord(
            name="netra.access",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="request completed",
            args=(),
            exc_info=None,
        )
        record.method = "GET"
        record.path = "/api/v1/health"
        record.status_code = 200
        record.duration_ms = 1.23

        payload = json.loads(JsonFormatter().format(record))
    finally:
        trace_id_var.reset(token)

    assert payload["level"] == "INFO"
    assert payload["message"] == "request completed"
    assert payload["trace_id"] == "trace-teste"
    assert payload["method"] == "GET"
    assert payload["status_code"] == 200
    assert payload["duration_ms"] == 1.23


def test_configure_logging_is_idempotent() -> None:
    configure_logging("DEBUG")
    configure_logging("DEBUG")
    handlers = [h for h in logging.getLogger().handlers if h.get_name() == "netra-json"]
    assert len(handlers) == 1


def test_uvicorn_access_log_with_query_is_disabled() -> None:
    configure_logging("INFO")
    assert logging.getLogger("uvicorn.access").disabled is True
