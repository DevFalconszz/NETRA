"""Avaliação experimental de regras sintéticas, sem efeitos nem persistência."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from types import MappingProxyType
from uuid import UUID

from app.adapters.contracts import MetricSample
from app.models import IncidentSeverity, MetricName


@dataclass(frozen=True)
class Rule:
    metric: MetricName
    open_at: float
    recover_below: float
    severity: IncidentSeverity
    cycles: int = 3


RULES = MappingProxyType({
    MetricName.cpu: Rule(MetricName.cpu, 90, 80, IncidentSeverity.high),
    MetricName.memory: Rule(MetricName.memory, 90, 85, IncidentSeverity.medium),
    MetricName.latency: Rule(MetricName.latency, 100, 60, IncidentSeverity.high),
    MetricName.packet_loss: Rule(MetricName.packet_loss, 5, 1, IncidentSeverity.critical),
})


class Transition(str, Enum):
    opened = "opened"
    resolved = "resolved"


@dataclass(frozen=True)
class RuleState:
    asset_id: UUID
    metric: MetricName
    active: bool = False
    consecutive: int = 0
    last_captured_at: datetime | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.asset_id, UUID) or not isinstance(self.metric, MetricName) or self.metric not in RULES:
            raise ValueError("Estado ou métrica sem regra.")
        if not isinstance(self.active, bool) or isinstance(self.consecutive, bool) or not isinstance(self.consecutive, int):
            raise ValueError("Estado da regra inválido.")
        if not 0 <= self.consecutive < RULES[self.metric].cycles:
            raise ValueError("Contador da regra inválido.")
        if self.last_captured_at is not None and (not isinstance(self.last_captured_at, datetime)
                                                   or self.last_captured_at.utcoffset() is None):
            raise ValueError("Horário da regra exige fuso.")


def evaluate(state: RuleState, sample: MetricSample | None) -> tuple[RuleState, Transition | None]:
    """Avalia uma amostra nova ou ausência; não cria nem altera incidentes.

    Uma ausência quebra a sequência sem alterar o estado ativo. Amostras
    repetidas ou fora de ordem são recusadas, não contadas como novos ciclos.
    """
    if not isinstance(state, RuleState) or not isinstance(state.asset_id, UUID) or state.metric not in RULES:
        raise ValueError("Estado ou métrica sem regra.")
    if sample is None:
        return RuleState(state.asset_id, state.metric, state.active, 0, state.last_captured_at), None
    if not isinstance(sample, MetricSample):
        raise ValueError("Amostra canônica obrigatória.")
    # Não confiar em modelos criados com model_construct/model_copy.
    sample = MetricSample.model_validate(sample.model_dump())
    if sample.asset_id != state.asset_id or sample.metric != state.metric:
        raise ValueError("Amostra não pertence ao estado da regra.")
    if state.last_captured_at is not None and sample.captured_at <= state.last_captured_at:
        raise ValueError("Amostra repetida ou fora de ordem.")
    rule = RULES[state.metric]
    matches = sample.value < rule.recover_below if state.active else sample.value >= rule.open_at
    count = state.consecutive + 1 if matches else 0
    transition = None
    active = state.active
    if count >= rule.cycles:
        active = not state.active
        transition = Transition.opened if active else Transition.resolved
        count = 0
    return RuleState(state.asset_id, state.metric, active, count, sample.captured_at), transition
