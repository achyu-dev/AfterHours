"""Check the public HTTP contract without starting a network listener."""

from fastapi.testclient import TestClient

from backend.main import app


def test_health_exposes_only_service_status() -> None:
    with TestClient(app) as client:
        response = client.get("/health", follow_redirects=False)
        assert client.post("/local/session", json={}).status_code == 404

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {"status": "ok"}
