"""Unidades canônicas do contrato de telemetria, sem conversão por fornecedor."""

from types import MappingProxyType

from app.models import MetricName, MetricUnit

METRIC_UNITS = MappingProxyType({
    MetricName.cpu: MetricUnit.percent,
    MetricName.memory: MetricUnit.percent,
    MetricName.uptime: MetricUnit.seconds,
    MetricName.latency: MetricUnit.milliseconds,
    MetricName.packet_loss: MetricUnit.percent,
})

PERCENT_METRICS = frozenset({MetricName.cpu, MetricName.memory, MetricName.packet_loss})
