from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.database import SessionLocal, engine, is_database_available
from app.main import app
from app.models.dataset import Dataset


client = TestClient(app)
FIXTURE_PATH = Path(__file__).resolve().parent / "fixtures" / "sample_phase2_violations.csv"


def _phase2_tables_ready() -> bool:
    if not is_database_available():
        return False
    try:
        with engine.connect() as connection:
            return bool(
                connection.execute(
                    text("SELECT to_regclass('public.violation_records_cleaned')")
                ).scalar()
            )
    except Exception:
        return False


def _count(table_name: str, dataset_id: UUID) -> int:
    with engine.connect() as connection:
        return int(
            connection.execute(
                text(
                    f"SELECT count(*) FROM {table_name} "
                    "WHERE dataset_id = CAST(:dataset_id AS uuid)"
                ),
                {"dataset_id": str(dataset_id)},
            ).scalar()
            or 0
        )


def _delete_dataset(dataset_id: UUID) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("DELETE FROM datasets WHERE id = CAST(:dataset_id AS uuid)"),
            {"dataset_id": str(dataset_id)},
        )


@pytest.mark.skipif(not _phase2_tables_ready(), reason="PostgreSQL/PostGIS Phase 2 tables are unavailable.")
def test_phase2_processing_summaries_and_reprocessing_idempotency() -> None:
    dataset_id: UUID | None = None
    db = SessionLocal()
    try:
        dataset = Dataset(
            name="sample_phase2_violations",
            original_filename=FIXTURE_PATH.name,
            stored_filename=FIXTURE_PATH.name,
            file_path=str(FIXTURE_PATH),
            file_size_bytes=FIXTURE_PATH.stat().st_size,
            row_count=10,
            status="profiled",
        )
        db.add(dataset)
        db.commit()
        db.refresh(dataset)
        dataset_id = dataset.id
    finally:
        db.close()

    try:
        first_response = client.post(f"/api/v1/datasets/{dataset_id}/process")
        assert first_response.status_code == 200
        first_payload = first_response.json()
        assert first_payload["status"] == "completed"
        assert first_payload["cleaned_rows"] == 10
        assert first_payload["invalid_rows"] == 0

        assert _count("violation_records_cleaned", dataset_id) == 10
        assert _count("violation_types_exploded", dataset_id) >= 10
        assert _count("dataset_processing_summaries", dataset_id) == 1
        assert _count("data_quality_issues", dataset_id) > 0

        summary_response = client.get(f"/api/v1/datasets/{dataset_id}/processing-summary")
        assert summary_response.status_code == 200
        summary = summary_response.json()
        assert summary["cleaned_rows"] == 10
        assert summary["duplicate_records"] == 2
        assert summary["records_with_valid_coordinates"] > 0

        quality_response = client.get(f"/api/v1/datasets/{dataset_id}/quality-issues")
        assert quality_response.status_code == 200
        assert quality_response.json()["total"] > 0

        vehicle_response = client.get(f"/api/v1/datasets/{dataset_id}/vehicle-summary")
        assert vehicle_response.status_code == 200
        vehicle_summary = vehicle_response.json()
        assert vehicle_summary["effective_vehicle_type_counts"]["bus"] == 1
        assert vehicle_summary["effective_vehicle_type_counts"]["unknown"] >= 1

        with engine.connect() as connection:
            geom_count = int(
                connection.execute(
                    text(
                        """
                        SELECT count(*)
                        FROM violation_records_cleaned
                        WHERE dataset_id = CAST(:dataset_id AS uuid)
                          AND latitude BETWEEN 8 AND 38
                          AND longitude BETWEEN 68 AND 98
                          AND geom IS NOT NULL
                        """
                    ),
                    {"dataset_id": str(dataset_id)},
                ).scalar()
                or 0
            )
        assert geom_count > 0

        second_response = client.post(f"/api/v1/datasets/{dataset_id}/process")
        assert second_response.status_code == 200
        assert second_response.json()["status"] == "completed"
        assert _count("violation_records_cleaned", dataset_id) == 10
        assert _count("dataset_processing_summaries", dataset_id) == 1
    finally:
        if dataset_id is not None:
            _delete_dataset(dataset_id)
