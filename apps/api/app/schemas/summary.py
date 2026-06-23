from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class ProcessingSummaryResponse(BaseModel):
    dataset_id: UUID
    total_rows: int
    processed_rows: int
    cleaned_rows: int
    invalid_rows: int
    records_with_valid_coordinates: int
    records_with_invalid_coordinates: int
    records_with_missing_timestamp: int
    records_with_missing_vehicle_type: int
    records_with_missing_violation_type: int
    date_min_utc: datetime | None = None
    date_max_utc: datetime | None = None
    date_min_ist: datetime | None = None
    date_max_ist: datetime | None = None
    named_junction_records: int
    no_junction_records: int
    unique_police_stations: int
    unique_junctions: int
    unique_vehicle_types: int
    unique_effective_vehicle_types: int
    unique_anonymized_vehicles: int
    unique_devices: int
    unique_created_by_users: int
    approved_records: int
    rejected_records: int
    unvalidated_records: int
    duplicate_records: int
    processing_records: int
    scita_sent_records: int
    scita_not_sent_records: int
    scita_unknown_records: int
    multi_violation_records: int
    single_violation_records: int
    vehicle_type_correction_count: int
    vehicle_type_correction_rate: float
    average_evidence_confidence: float
    average_vehicle_obstruction: float
    average_violation_severity: float
    summary_json: dict[str, Any] | None = None


class ValidationSummaryResponse(BaseModel):
    dataset_id: UUID
    validation_summary: dict[str, int]
    average_evidence_confidence: float
    approved_records: int
    rejected_records: int
    unvalidated_records: int
    duplicate_records: int
    processing_records: int


class VehicleSummaryResponse(BaseModel):
    dataset_id: UUID
    raw_vehicle_type_counts: dict[str, int]
    effective_vehicle_type_counts: dict[str, int]
    updated_vehicle_type_available: int
    vehicle_type_correction_count: int
    vehicle_type_correction_rate: float
    average_obstruction_score: float
    obstruction_score_by_vehicle_type: dict[str, float]


class ViolationSummaryResponse(BaseModel):
    dataset_id: UUID
    normalized_violation_counts: dict[str, int]
    severity_distribution: dict[str, int]
    single_violation_records: int
    multi_violation_records: int
    top_violation_combinations: list[dict[str, Any]]


class TimeSummaryResponse(BaseModel):
    dataset_id: UUID
    hourly_records: dict[str, int]
    time_window_records: dict[str, int]
    day_of_week_records: dict[str, int]
    monthly_records: dict[str, int]

