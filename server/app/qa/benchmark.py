"""Mede respostas sequenciais de inventário sintético em SQLite descartável."""

import argparse
import logging
import math
import platform
import tempfile
import time
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.core.sessions import create_session
from app.db import get_db
from app.main import app
from app.models import Asset, AssetSource, AssetStatus, AssetType, User
from app.seed import seed_database


def benchmark(requests: int = 100) -> dict:
    if isinstance(requests, bool) or not isinstance(requests, int) or not 10 <= requests <= 1000:
        raise ValueError("Número de requisições deve estar entre 10 e 1000.")
    with tempfile.TemporaryDirectory(prefix="netra-benchmark-") as directory:
        url = f"sqlite:///{Path(directory) / 'benchmark.db'}"
        config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
        config.set_main_option("sqlalchemy.url", url)
        command.upgrade(config, "head")
        engine = create_engine(url)
        factory = sessionmaker(bind=engine, expire_on_commit=False)
        try:
            with factory() as db:
                seed_database(db)
                first = db.scalars(select(Asset).order_by(Asset.id)).first()
                for index in range(196):
                    db.add(Asset(id=str(uuid5(NAMESPACE_URL, f"netra-benchmark:{index}")),
                                 site_id=first.site_id, name=f"SINTETICO-{index:03d}",
                                 type=AssetType.switch, status=AssetStatus.healthy, source=AssetSource.mock,
                                 created_at=first.created_at, updated_at=first.updated_at))
                db.commit()
                user = db.scalar(select(User).where(User.username == "ana.sintetica"))
                token = create_session(db, user).access_token

            def temporary_db():
                with factory() as db:
                    yield db

            previous = app.dependency_overrides.get(get_db)
            app.dependency_overrides[get_db] = temporary_db
            access_logger = logging.getLogger("netra.access")
            previous_disabled = access_logger.disabled
            access_logger.disabled = True
            try:
                with TestClient(app) as client:
                    headers = {"Authorization": f"Bearer {token}"}
                    warmup = client.get("/api/v1/assets?limit=200", headers=headers)
                    if warmup.status_code != 200 or warmup.json()["pagination"]["total"] != 200:
                        raise RuntimeError("Preparação sintética inválida.")
                    times = []
                    errors = 0
                    for _ in range(requests):
                        start = time.perf_counter()
                        response = client.get("/api/v1/assets?limit=200", headers=headers)
                        times.append((time.perf_counter() - start) * 1000)
                        errors += response.status_code != 200
            finally:
                access_logger.disabled = previous_disabled
                if previous is None:
                    app.dependency_overrides.pop(get_db, None)
                else:
                    app.dependency_overrides[get_db] = previous
            times.sort()
            return {"requests": requests, "assets": 200, "errors": errors,
                    "p95_ms": round(times[math.ceil(0.95 * len(times)) - 1], 2),
                    "python": platform.python_version(), "method": "TestClient sequencial, SQLite temporário"}
        finally:
            engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requests", type=int, default=100)
    args = parser.parse_args()
    try:
        result = benchmark(args.requests)
    except ValueError as exc:
        parser.error(str(exc))
    print(f"Método: {result['method']}; Python {result['python']}; ativos: {result['assets']}")
    print(f"Requisições: {result['requests']}; erros: {result['errors']}; p95: {result['p95_ms']} ms")
    print("Sem rede, concorrência ou equipamentos reais; não comprova produção.")
    return int(result["errors"] != 0)


if __name__ == "__main__":
    raise SystemExit(main())
