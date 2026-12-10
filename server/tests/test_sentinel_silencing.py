from datetime import datetime, timedelta, timezone

import pytest

from app.sentinel.rules import Transition
from app.sentinel.silencing import NotificationState, consume, snooze

NOW = datetime(2026, 12, 10, tzinfo=timezone.utc)


def test_open_is_deduplicated_until_resolved():
    state, notify = consume(NotificationState(), Transition.opened, now=NOW)
    assert notify and state.active
    state, notify = consume(state, Transition.opened, now=NOW)
    assert not notify and state.active
    state, notify = consume(state, Transition.resolved, now=NOW)
    assert not notify and not state.active
    _, notify = consume(state, Transition.opened, now=NOW)
    assert notify


def test_snooze_suppresses_notification_not_transition_and_expires_at_boundary():
    until = NOW + timedelta(hours=1)
    state = snooze(NotificationState(), until=until, now=NOW)
    state, notify = consume(state, Transition.opened, now=NOW)
    assert state.active and not notify
    state, _ = consume(state, Transition.resolved, now=NOW)
    state, notify = consume(state, Transition.opened, now=until)
    assert state.active and notify


@pytest.mark.parametrize("until", [NOW, NOW - timedelta(seconds=1), NOW.replace(tzinfo=None)])
def test_rejects_invalid_snooze(until):
    with pytest.raises(ValueError):
        snooze(NotificationState(), until=until, now=NOW)


def test_rejects_naive_clock_and_untyped_transitions():
    with pytest.raises(ValueError):
        consume(NotificationState(), Transition.opened, now=NOW.replace(tzinfo=None))
    with pytest.raises(ValueError):
        consume(NotificationState(), "opened", now=NOW)
