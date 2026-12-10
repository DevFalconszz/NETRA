"""Deduplicação e silenciamento em memória; não envia notificações."""

from dataclasses import dataclass
from datetime import datetime, timezone

from app.sentinel.rules import Transition


def _aware(value: datetime) -> bool:
    return isinstance(value, datetime) and value.utcoffset() is not None


@dataclass(frozen=True)
class NotificationState:
    """Estado para uma única chave (ativo, métrica e regra), mantida pelo chamador."""

    active: bool = False
    snoozed_until: datetime | None = None

    def __post_init__(self):
        if not isinstance(self.active, bool):
            raise ValueError("Estado ativo deve ser booleano.")
        if self.snoozed_until is not None and not _aware(self.snoozed_until):
            raise ValueError("Silenciamento exige data com fuso.")


def snooze(state: NotificationState, *, until: datetime, now: datetime) -> NotificationState:
    if not isinstance(state, NotificationState) or not _aware(until) or not _aware(now) or until <= now:
        raise ValueError("Silenciamento exige data futura com fuso.")
    return NotificationState(state.active, until.astimezone(timezone.utc))


def consume(state: NotificationState, transition: Transition, *, now: datetime) -> tuple[NotificationState, bool]:
    """Retorna novo estado e decisão para abertura; encerramento nunca notifica.

    A transição deve ser registrada independentemente da decisão. O estado
    não é durável; o chamador deve isolá-lo por chave e persistir atomicamente
    antes de considerar entrega ou deduplicação garantidas em produção.
    """
    if not isinstance(state, NotificationState) or not isinstance(transition, Transition) or not _aware(now):
        raise ValueError("Estado, transição e horário válidos são obrigatórios.")
    if transition is Transition.resolved:
        return NotificationState(False, state.snoozed_until), False
    notify = not state.active and (state.snoozed_until is None or now >= state.snoozed_until)
    return NotificationState(True, state.snoozed_until), notify
