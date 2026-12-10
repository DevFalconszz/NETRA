import pytest

from app.db import get_db
from app.main import app
from app.qa.benchmark import benchmark


def test_benchmark_uses_synthetic_database_and_restores_override():
    def sentinel():
        yield None

    original = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = sentinel
    try:
        result = benchmark(10)
        assert result["assets"] == 200
        assert result["requests"] == 10 and result["errors"] == 0
        assert result["p95_ms"] >= 0
        assert app.dependency_overrides[get_db] is sentinel
    finally:
        if original is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = original


@pytest.mark.parametrize("requests", [True, 9, 1001, 10.5])
def test_invalid_workload_rejected(requests):
    with pytest.raises(ValueError):
        benchmark(requests)
