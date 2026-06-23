from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint_returns_ok() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["service"] == "curbflow-api"


def test_map_provider_works_without_token() -> None:
    response = client.get("/api/v1/maps/provider")

    assert response.status_code == 200
    assert response.json()["provider"] == "mappls"
    assert "configured" in response.json()


def test_map_token_handles_missing_token() -> None:
    response = client.get("/api/v1/maps/token")

    assert response.status_code == 200
    assert response.json()["provider"] == "mappls"
    assert response.json()["configured"] is False
    assert response.json()["access_token"] is None

