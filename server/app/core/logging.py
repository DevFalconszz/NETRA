"""Logging estruturado em JSON com correlação por `trace_id`.

Regras: nada de senha, token, header de autorização ou query string em log.
O `trace_id` viaja em um `ContextVar`, então toda linha emitida durante uma
requisição carrega o mesmo identificador.
"""

from __future__ import annotations

import json
import logging
import sys
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any

trace_id_var: ContextVar[str] = ContextVar("trace_id", default="-")

_EXTRA_FIELDS = ("method", "path", "status_code", "duration_ms", "event")
_HANDLER_NAME = "netra-json"


class JsonFormatter(logging.Formatter):
    """Serializa cada registro como uma linha JSON."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "trace_id": trace_id_var.get(),
        }
        for field in _EXTRA_FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value

        if record.exc_info:
            payload["exc_type"] = record.exc_info[0].__name__ if record.exc_info[0] else "Exception"

        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(level: str = "INFO") -> None:
    """Configura o logger raiz uma única vez, sem duplicar handlers."""
    root = logging.getLogger()
    root.setLevel(level.upper())
    for handler in list(root.handlers):
        if handler.get_name() == _HANDLER_NAME:
            root.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    handler.set_name(_HANDLER_NAME)
    handler.setFormatter(JsonFormatter())
    root.addHandler(handler)

    # O access log do Uvicorn inclui query string; nossa linha JSON não.
    logging.getLogger("uvicorn.access").disabled = True
    # Clientes HTTP registram a URL completa, inclusive query; não logue em INFO.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
