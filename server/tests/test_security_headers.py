from fastapi.testclient import TestClient

from app.main import app


def test_headers_on_success_and_error_responses():
    client = TestClient(app, raise_server_exceptions=False)
    for path in ("/api/v1/health", "/api/v1/assets", "/rota-inexistente"):
        response = client.get(path)
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        assert response.headers["referrer-policy"] == "no-referrer"
        assert response.headers["cache-control"] == "no-store"
        assert "default-src 'none'" in response.headers["content-security-policy"]


def test_hsts_only_over_https():
    assert "strict-transport-security" not in TestClient(app).get("/api/v1/health").headers
    secure = TestClient(app, base_url="https://testserver").get("/api/v1/health")
    assert secure.headers["strict-transport-security"].startswith("max-age=")


def test_docs_page_is_not_blocked_by_csp():
    response = TestClient(app).get("/api/v1/docs")
    assert response.status_code == 200
    assert "content-security-policy" not in response.headers
