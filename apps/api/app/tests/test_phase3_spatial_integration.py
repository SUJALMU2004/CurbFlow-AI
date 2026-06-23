from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.database import SessionLocal, engine, is_database_available
from app.main import app
from app.models.dataset import Dataset
from app.models.processing_summary import DatasetProcessingSummary
from app.models.violation_cleaned import ViolationCleaned
from app.models.violation_exploded import ViolationExploded

client = TestClient(app)


def _phase3_tables_ready() -> bool:
    if not is_database_available():
        return False
    try:
        with engine.connect() as connection:
            tables = connection.execute(
                text(
                    """
                    SELECT
                        to_regclass('public.violation_records_cleaned') IS NOT NULL
                        AND to_regclass('public.spatial_hotspots') IS NOT NULL
                        AND to_regclass('public.corridor_intelligence') IS NOT NULL
                    """
                )
            ).scalar()
            return bool(tables)
    except Exception:
        return False


def _delete_dataset(dataset_id: UUID) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("DELETE FROM datasets WHERE id = CAST(:dataset_id AS uuid)"),
            {"dataset_id": str(dataset_id)},
        )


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


def _seed_phase2_outputs() -> UUID:
    fixture_path = Path(__file__).resolve().parent / "fixtures" / "sample_phase2_violations.csv"
    db = SessionLocal()
    try:
        dataset = Dataset(
            name="phase3_synthetic",
            original_filename="phase3_synthetic.csv",
            stored_filename="phase3_synthetic.csv",
            file_path=str(fixture_path),
            file_size_bytes=fixture_path.stat().st_size,
            row_count=60,
            status="processed",
        )
        db.add(dataset)
        db.flush()

        start_date = date(2024, 3, 1)
        for index in range(60):
            created_date = start_date + timedelta(days=index % 5)
            is_named = index < 25
            cleaned = ViolationCleaned(
                dataset_id=dataset.id,
                source_row_number=index + 1,
                record_hash=f"phase3-hash-{index if index < 58 else index - 2}",
                raw_reference_id=str(index + 1),
                created_datetime_utc=datetime(2024, 3, 1, 3, index % 60, tzinfo=timezone.utc),
                created_datetime_ist=datetime(2024, 3, 1, 8, index % 60, tzinfo=timezone.utc),
                created_date=created_date,
                created_hour=8,
                day_of_week=index % 7,
                day_name=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][index % 7],
                is_weekend=index % 7 in {5, 6},
                month=3,
                time_window="morning_peak" if index % 2 == 0 else "midday",
                time_window_label="Morning Peak",
                latitude=12.9701 + ((index % 3) * 0.0001),
                longitude=77.5901 + ((index % 3) * 0.0001),
                police_station="Central",
                junction_name="MG Road Junction" if is_named else None,
                is_named_junction=is_named,
                hotspot_seed_type="junction" if is_named else "road_segment_candidate",
                location_text="Outer Ring Road near test corridor",
                normalized_location_text="outer_ring_road_near_test_corridor",
                vehicle_type_raw="CAR",
                effective_vehicle_type=["car", "bus", "van"][index % 3],
                vehicle_obstruction_score=[2.0, 3.0, 2.5][index % 3],
                violation_type_raw="PARKING NEAR TRAFFIC LIGHT OR ZEBRA CROSS",
                violation_count=2 if index % 4 == 0 else 1,
                primary_violation="parking_near_signal_zebra",
                violation_severity_score=2.6 if index % 4 == 0 else 2.0,
                multi_violation_complexity=0.5 if index % 4 == 0 else 0.0,
                validation_status="approved" if index % 3 else "processing",
                evidence_confidence_score=1.0 if index % 3 else 0.65,
                data_sent_to_scita=index % 2 == 0,
                scita_status_normalized="scita_sent" if index % 2 == 0 else "scita_not_sent",
                device_id="device-1",
                created_by_id="user-1",
                anonymized_vehicle_id=f"vehicle-{index % 8}",
                location_quality_score=1.0,
                data_quality_flags={},
            )
            db.add(cleaned)
            db.flush()
            db.add(
                ViolationExploded(
                    dataset_id=dataset.id,
                    cleaned_record_id=cleaned.id,
                    source_row_number=index + 1,
                    violation_type="PARKING NEAR TRAFFIC LIGHT OR ZEBRA CROSS",
                    normalized_violation_type="parking_near_signal_zebra",
                    violation_severity_weight=2.6,
                    violation_category="parking",
                    created_datetime_ist=cleaned.created_datetime_ist,
                    created_date=created_date,
                    created_hour=8,
                    time_window=cleaned.time_window,
                    police_station="Central",
                    junction_name=cleaned.junction_name,
                    is_named_junction=is_named,
                    latitude=cleaned.latitude,
                    longitude=cleaned.longitude,
                )
            )

        db.add(
            DatasetProcessingSummary(
                dataset_id=dataset.id,
                total_rows=60,
                processed_rows=60,
                cleaned_rows=60,
                invalid_rows=0,
                records_with_valid_coordinates=60,
                records_with_invalid_coordinates=0,
                date_min_ist=datetime(2024, 3, 1, tzinfo=timezone.utc),
                date_max_ist=datetime(2024, 3, 5, tzinfo=timezone.utc),
                named_junction_records=25,
                no_junction_records=35,
                unique_police_stations=1,
                unique_junctions=1,
                unique_vehicle_types=3,
                unique_effective_vehicle_types=3,
                unique_anonymized_vehicles=8,
                approved_records=40,
                processing_records=20,
                multi_violation_records=15,
                single_violation_records=45,
                average_evidence_confidence=0.88,
                average_vehicle_obstruction=2.5,
                average_violation_severity=2.15,
                summary_json={},
            )
        )
        db.commit()
        return dataset.id
    finally:
        db.close()


@pytest.mark.skipif(not _phase3_tables_ready(), reason="PostgreSQL/PostGIS Phase 3 tables are unavailable.")
def test_phase3_generation_layers_and_regeneration_idempotency() -> None:
    dataset_id = _seed_phase2_outputs()
    try:
        response = client.post(f"/api/v1/datasets/{dataset_id}/generate-spatial-intelligence")
        assert response.status_code == 200
        payload = response.json()
        assert payload["junction_hotspots"] > 0
        assert payload["hidden_bottlenecks"] > 0
        assert payload["corridors"] > 0

        assert _count("spatial_hotspots", dataset_id) == payload["junction_hotspots"] + payload["hidden_bottlenecks"]
        assert _count("corridor_intelligence", dataset_id) == payload["corridors"]

        hotspot_response = client.get(f"/api/v1/hotspots?dataset_id={dataset_id}")
        hidden_response = client.get(f"/api/v1/hidden-bottlenecks?dataset_id={dataset_id}")
        corridor_response = client.get(f"/api/v1/corridors?dataset_id={dataset_id}")
        assert hotspot_response.status_code == 200
        assert hidden_response.status_code == 200
        assert corridor_response.status_code == 200
        assert hotspot_response.json()["total"] > 0
        assert hidden_response.json()["total"] > 0
        assert corridor_response.json()["total"] > 0

        hotspot_id = hotspot_response.json()["items"][0]["id"]
        hidden_id = hidden_response.json()["items"][0]["id"]
        corridor_id = corridor_response.json()["items"][0]["id"]
        assert client.get(f"/api/v1/hotspots/{hotspot_id}").status_code == 200
        assert client.get(f"/api/v1/hidden-bottlenecks/{hidden_id}").status_code == 200
        assert client.get(f"/api/v1/corridors/{corridor_id}").status_code == 200

        geojson_response = client.get(f"/api/v1/maps/hotspots.geojson?dataset_id={dataset_id}")
        geojson_multi_risk_response = client.get(
            f"/api/v1/maps/hotspots.geojson?dataset_id={dataset_id}&risk_levels=high,critical"
        )
        geojson_invalid_risk_response = client.get(
            f"/api/v1/maps/hotspots.geojson?dataset_id={dataset_id}&risk_levels=high,blocked"
        )
        hidden_geojson_response = client.get(f"/api/v1/maps/hidden-bottlenecks.geojson?dataset_id={dataset_id}")
        heatmap_response = client.get(f"/api/v1/maps/heatmap?dataset_id={dataset_id}")
        corridor_geojson_response = client.get(f"/api/v1/maps/corridors.geojson?dataset_id={dataset_id}")
        assert geojson_response.json()["type"] == "FeatureCollection"
        assert geojson_multi_risk_response.status_code == 200
        assert geojson_multi_risk_response.json()["type"] == "FeatureCollection"
        assert geojson_invalid_risk_response.status_code == 400
        assert hidden_geojson_response.json()["type"] == "FeatureCollection"
        assert corridor_geojson_response.json()["type"] == "FeatureCollection"
        assert 0 < len(heatmap_response.json()["points"]) <= 1000

        second_response = client.post(f"/api/v1/datasets/{dataset_id}/generate-spatial-intelligence")
        assert second_response.status_code == 200
        assert second_response.json()["junction_hotspots"] == payload["junction_hotspots"]
        assert _count("corridor_intelligence", dataset_id) == payload["corridors"]
    finally:
        _delete_dataset(dataset_id)
