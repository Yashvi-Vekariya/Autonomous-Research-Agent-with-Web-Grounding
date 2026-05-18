from fastapi.testclient import TestClient

from backend.main import create_app


def test_health(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "test")
    client = TestClient(create_app())
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

