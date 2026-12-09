from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.credentials import hash_token
from app.core.sessions import (
    create_session,
    get_user_for_access,
    revoke_access,
    rotate_refresh,
)
from app.models import AuthSession, ConsumedRefreshToken, User, UserRole


def make_user(db: Session) -> User:
    user = User(username="teste", password_hash="invalido", role=UserRole.viewer)
    db.add(user)
    db.commit()
    return user


def test_rotation_and_reuse_revokes_chain(session: Session) -> None:
    user = make_user(session)
    first = create_session(session, user)
    assert get_user_for_access(session, first.access_token).id == user.id
    second = rotate_refresh(session, first.refresh_token)
    assert second is not None
    assert get_user_for_access(session, first.access_token) is None
    assert get_user_for_access(session, second.access_token).id == user.id
    assert session.get(ConsumedRefreshToken, hash_token(first.refresh_token)) is not None
    assert rotate_refresh(session, first.refresh_token) is None
    assert get_user_for_access(session, second.access_token) is None
    assert rotate_refresh(session, second.refresh_token) is None


def test_logout_and_expiration(session: Session) -> None:
    user = make_user(session)
    pair = create_session(session, user)
    assert revoke_access(session, pair.access_token)
    assert not revoke_access(session, pair.access_token)
    assert rotate_refresh(session, pair.refresh_token) is None
    pair = create_session(session, user)
    record = session.execute(select(AuthSession).where(AuthSession.access_hash == hash_token(pair.access_token))).scalar_one()
    record.access_expires_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=1)
    record.refresh_expires_at = record.access_expires_at
    session.commit()
    assert get_user_for_access(session, pair.access_token) is None
    assert rotate_refresh(session, pair.refresh_token) is None


def test_disabled_user_cannot_access_or_refresh(session: Session) -> None:
    user = make_user(session)
    pair = create_session(session, user)
    user.disabled_at = datetime.now(timezone.utc)
    session.commit()
    assert get_user_for_access(session, pair.access_token) is None
    assert rotate_refresh(session, pair.refresh_token) is None


def test_concurrent_refresh_only_one_succeeds_and_reuse_revokes(session: Session, migrated_engine) -> None:
    user = make_user(session)
    pair = create_session(session, user)
    factory = sessionmaker(bind=migrated_engine, expire_on_commit=False)
    barrier = Barrier(2)

    def attempt():
        with factory() as db:
            barrier.wait(timeout=10)
            return rotate_refresh(db, pair.refresh_token)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: attempt(), range(2)))
    successes = [result for result in results if result is not None]
    assert len(successes) == 1
    session.expire_all()
    assert get_user_for_access(session, successes[0].access_token) is None
