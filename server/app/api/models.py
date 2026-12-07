"""Modelos de resposta dos endpoints de saúde."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    version: str
    time: datetime


class Readiness(BaseModel):
    status: Literal["ready", "not_ready"]
    checks: dict[str, Literal["ok", "error", "pending"]] = Field(default_factory=dict)
