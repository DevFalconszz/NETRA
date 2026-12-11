"""Reprodução sintética opt-in; não cria incidentes nem representa coleta ao vivo."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.adapters.mock import MockAdapter
from app.models import IncidentSeverity, MetricName
from app.sentinel.rules import RULES, RuleState, Transition, evaluate


@dataclass(frozen=True)
class ReplayEvent:
    asset_id: UUID
    metric: MetricName
    captured_at: datetime
    transition: Transition
    severity: IncidentSeverity


def replay_mock(adapter: MockAdapter, since: datetime, until: datetime) -> tuple[ReplayEvent, ...]:
    """Avalia amostras existentes em ordem; lacunas não são ciclos de coleta.

    Estados são locais à chamada. Transições são diagnósticos, não incidentes.
    Repetições por ativo/métrica/hora são rejeitadas pelo avaliador.
    """
    if type(adapter) is not MockAdapter:
        raise ValueError("Reprodução disponível apenas para o adaptador mock.")
    states: dict[tuple[UUID, MetricName], RuleState] = {}
    events: list[ReplayEvent] = []
    for asset in adapter.list_assets(timeout_seconds=1):
        samples = adapter.read_metrics(asset.id, since, until, timeout_seconds=1)
        for sample in sorted(samples, key=lambda item: (item.captured_at, str(item.id))):
            if sample.metric not in RULES:
                continue
            key = (asset.id, sample.metric)
            state, transition = evaluate(states.get(key, RuleState(*key)), sample)
            states[key] = state
            if transition is not None:
                events.append(ReplayEvent(asset.id, sample.metric, sample.captured_at,
                                          transition, RULES[sample.metric].severity))
    return tuple(sorted(events, key=lambda item: (item.captured_at, str(item.asset_id), item.metric.value)))
