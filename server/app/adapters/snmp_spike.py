"""Spike local: valida TimeTicks sintético, sem cliente SNMP ou acesso à rede.

Não converte o tempo do agente em uptime do equipamento: são conceitos distintos.
"""

from decimal import Decimal


def synthetic_agent_ticks_to_seconds(value: object) -> Decimal:
    """Converte TimeTicks (centésimos de segundo, inteiro sem sinal de 32 bits)."""
    if type(value) is not int or not 0 <= value <= 2**32 - 1:
        raise ValueError("TimeTicks sintético inválido.")
    return Decimal(value) / Decimal(100)
