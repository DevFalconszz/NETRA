"""Demonstração opt-in do scheduler com fixtures locais, sem persistência."""

import threading
from uuid import UUID

from app.adapters.mock import MockAdapter
from app.core.logging import configure_logging
from app.sentinel.scheduler import SyntheticScheduler

_SOURCE = UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")


def main() -> int:
    configure_logging("INFO")
    scheduler = SyntheticScheduler(_SOURCE, MockAdapter())
    scheduler.start()
    print("Scheduler sintético ativo; Ctrl+C para parar. Nenhum dado é persistido.", flush=True)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        stopped = scheduler.stop(timeout_seconds=2)
    return 0 if stopped else 1


if __name__ == "__main__":
    raise SystemExit(main())
