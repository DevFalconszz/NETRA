"""Simulação local de decisões de notificação, sem entrega nem persistência."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.models import MetricName
from app.sentinel.replay import ReplayEvent
from app.sentinel.silencing import NotificationState, consume


@dataclass(frozen=True)
class ReplayDecision:
    event: ReplayEvent
    would_notify: bool


def simulate_notifications(events: tuple[ReplayEvent, ...]) -> tuple[ReplayDecision, ...]:
    """Aplica deduplicação por ativo e métrica a eventos em ordem cronológica.

    Cada execução começa vazia; não envia, persiste ou garante entrega.
    Silenciamentos externos não são simulados.
    """
    states: dict[tuple[UUID, MetricName], NotificationState] = {}
    result: list[ReplayDecision] = []
    previous: datetime | None = None
    for event in events:
        if not isinstance(event, ReplayEvent) or not isinstance(event.captured_at, datetime):
            raise ValueError("Evento de reprodução inválido.")
        if event.captured_at.utcoffset() is None or (previous is not None and event.captured_at < previous):
            raise ValueError("Eventos exigem horários com fuso e ordem cronológica.")
        previous = event.captured_at
        key = (event.asset_id, event.metric)
        state, notify = consume(states.get(key, NotificationState()), event.transition, now=event.captured_at)
        states[key] = state
        result.append(ReplayDecision(event, notify))
    return tuple(result)
