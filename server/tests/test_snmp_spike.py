from decimal import Decimal

import pytest

from app.adapters.snmp_spike import synthetic_agent_ticks_to_seconds


@pytest.mark.parametrize(("ticks", "seconds"), [
    (0, "0"), (1, "0.01"), (12345, "123.45"), (2**32 - 1, "42949672.95"),
])
def test_synthetic_ticks_converted_exactly(ticks, seconds):
    assert synthetic_agent_ticks_to_seconds(ticks) == Decimal(seconds)


@pytest.mark.parametrize("value", [-1, 2**32, True, 1.5, "100", None])
def test_invalid_ticks_are_rejected(value):
    with pytest.raises(ValueError):
        synthetic_agent_ticks_to_seconds(value)
