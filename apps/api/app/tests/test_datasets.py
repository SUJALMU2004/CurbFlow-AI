from fastapi.testclient import TestClient

from app.database import DatabaseUnavailableError
from app.main import app
from app.services import dataset_service


client = TestClient(app)


def test_upload_returns_clear_error_without_database(monkeypatch) -> None:
    def raise_unavailable(*args, **kwargs) -> None:
        raise DatabaseUnavailableError()

    monkeypatch.setattr(dataset_service, "ensure_database_available", raise_unavailable)

    response = client.post(
        "/api/v1/datasets/upload",
        files={"file": ("sample.csv", b"created_datetime\n2026-06-21T10:00:00Z\n", "text/csv")},
    )

    assert response.status_code == 503
    assert "Database not connected" in response.json()["detail"]
