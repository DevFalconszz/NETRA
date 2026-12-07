from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.auth_rate_limit import check_auth_limit
from app.models import AuthRateBucket


def test_username_limit_across_peers_and_reset(session: Session) -> None:
    for index in range(10):
        assert check_auth_limit(session, action="login", peer=f"peer-{index}", username="Alice", now=600).allowed
    denied = check_auth_limit(session, action="login", peer="other", username="alice", now=650)
    assert not denied.allowed
    assert denied.retry_after == 250
    assert check_auth_limit(session, action="login", peer="other", username="alice", now=900).allowed
    rows = session.execute(select(AuthRateBucket)).scalars().all()
    assert all("alice" not in row.bucket_key for row in rows)


def test_peer_limit_and_action_isolation(session: Session) -> None:
    for index in range(30):
        assert check_auth_limit(session, action="login", peer="same", username=f"u{index}", now=600).allowed
    assert not check_auth_limit(session, action="login", peer="same", username="another", now=600).allowed
    assert check_auth_limit(session, action="refresh", peer="same", now=600).allowed


def test_invalid_inputs_fail_closed(session: Session) -> None:
    with pytest.raises(ValueError):
        check_auth_limit(session, action="login", peer="ip", username="  ")
    with pytest.raises(ValueError):
        check_auth_limit(session, action="bad", peer="ip")


def test_concurrent_requests_share_limit(migrated_engine) -> None:
    factory = sessionmaker(bind=migrated_engine)
    barrier = Barrier(12)

    def attempt(index: int) -> bool:
        with factory() as db:
            barrier.wait(timeout=10)
            return check_auth_limit(db, action="login", peer=f"p{index}", username="same", now=600).allowed

    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(attempt, range(12)))
    assert sum(results) == 10
