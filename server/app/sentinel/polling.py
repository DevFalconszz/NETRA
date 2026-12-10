"""Política pura de polling; não inicia tarefas nem acessa fontes ou banco."""

import math
from dataclasses import dataclass

MIN_INTERVAL_SECONDS = 15
MAX_INTERVAL_SECONDS = 300
DEFAULT_INTERVAL_SECONDS = 60
DEFAULT_TIMEOUT_SECONDS = 10
JITTER_FRACTION = 0.10


def _finite_number(value: object) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


@dataclass(frozen=True)
class PollingPolicy:
    """Parâmetros de uma fonte; tempo em segundos, sem estado ou efeitos externos."""

    interval_seconds: float = DEFAULT_INTERVAL_SECONDS
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS

    def __post_init__(self) -> None:
        if not _finite_number(self.interval_seconds) or not MIN_INTERVAL_SECONDS <= self.interval_seconds <= MAX_INTERVAL_SECONDS:
            raise ValueError("interval_seconds deve estar entre 15 e 300 segundos.")
        if not _finite_number(self.timeout_seconds) or not 0.001 <= self.timeout_seconds <= self.interval_seconds:
            raise ValueError("timeout_seconds deve estar entre 0,001 e o intervalo configurado.")

    def next_delay_seconds(self, *, consecutive_failures: int, jitter_sample: float) -> float:
        """Calcula espera após ciclo: sucesso=0 falhas; primeira falha=1×.

        A amostra uniforme é fornecida pelo chamador (0 a 1), para evitar
        dependência de relógio ou gerador aleatório nesta política.
        """
        if isinstance(consecutive_failures, bool) or not isinstance(consecutive_failures, int) or consecutive_failures < 0:
            raise ValueError("consecutive_failures deve ser inteiro não negativo.")
        if not _finite_number(jitter_sample) or not 0 <= jitter_sample <= 1:
            raise ValueError("jitter_sample deve estar entre 0 e 1.")
        exponent = min(max(consecutive_failures - 1, 0), 5)
        base = min(MAX_INTERVAL_SECONDS, self.interval_seconds * (2 ** exponent))
        jittered = base * (1 + JITTER_FRACTION * (2 * jitter_sample - 1))
        return min(MAX_INTERVAL_SECONDS, max(MIN_INTERVAL_SECONDS, jittered))
