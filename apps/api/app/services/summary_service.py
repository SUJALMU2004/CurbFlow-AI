from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.database import ensure_database_available
from app.models.data_quality_issue import DataQualityIssue
from app.models.processing_summary import DatasetProcessingSummary
from app.models.violation_cleaned import ViolationCleaned
from app.models.violation_exploded import ViolationExploded
from app.schemas.summary import (
    ProcessingSummaryResponse,
    TimeSummaryResponse,
    ValidationSummaryResponse,
    VehicleSummaryResponse,
    ViolationSummaryResponse,
)


def _round(value: Any) -> float:
    return round(float(value or 0), 4)


def _count_by(db: Session, model, column, dataset_id: UUID, limit: int | None = None) -> dict[str, int]:
    query = (
        db.query(column, func.count())
        .filter(model.dataset_id == dataset_id)
        .group_by(column)
        .order_by(func.count().desc())
    )
    if limit:
        query = query.limit(limit)
    return {str(key if key is not None else "unknown"): int(count) for key, count in query.all()}


def _flag_count(db: Session, dataset_id: UUID, flag: str) -> int:
    return int(
        db.execute(
            text(
                """
                SELECT count(*)
                FROM violation_records_cleaned
                WHERE dataset_id = :dataset_id
                  AND data_quality_flags ? :flag
                """
            ),
            {"dataset_id": str(dataset_id), "flag": flag},
        ).scalar()
        or 0
    )


def _top_rows(db: Session, model, column, dataset_id: UUID, limit: int = 10) -> list[dict[str, Any]]:
    rows = (
        db.query(column, func.count())
        .filter(model.dataset_id == dataset_id)
        .filter(column.isnot(None))
        .group_by(column)
        .order_by(func.count().desc())
        .limit(limit)
        .all()
    )
    return [{"name": str(name), "count": int(count)} for name, count in rows]


def build_processing_summary(db: Session, dataset_id: UUID, total_rows: int, invalid_rows: int) -> DatasetProcessingSummary:
    cleaned_rows = db.query(func.count(ViolationCleaned.id)).filter(ViolationCleaned.dataset_id == dataset_id).scalar() or 0
    processed_rows = total_rows

    validation_summary = _count_by(db, ViolationCleaned, ViolationCleaned.validation_status, dataset_id)
    time_window_summary = _count_by(db, ViolationCleaned, ViolationCleaned.time_window, dataset_id)
    hourly_summary = _count_by(db, ViolationCleaned, ViolationCleaned.created_hour, dataset_id)
    day_of_week_summary = _count_by(db, ViolationCleaned, ViolationCleaned.day_name, dataset_id)
    vehicle_type_summary = _count_by(db, ViolationCleaned, ViolationCleaned.effective_vehicle_type, dataset_id)
    violation_type_summary = _count_by(db, ViolationExploded, ViolationExploded.normalized_violation_type, dataset_id)
    quality_issue_summary = _count_by(db, DataQualityIssue, DataQualityIssue.issue_type, dataset_id)

    aggregates = db.query(
        func.count(ViolationCleaned.id).filter(
            ViolationCleaned.latitude >= 8,
            ViolationCleaned.latitude <= 38,
            ViolationCleaned.longitude >= 68,
            ViolationCleaned.longitude <= 98,
        ),
        func.count(ViolationCleaned.id).filter(ViolationCleaned.is_named_junction.is_(True)),
        func.count(ViolationCleaned.id).filter(ViolationCleaned.is_named_junction.is_(False)),
        func.count(func.distinct(ViolationCleaned.police_station)),
        func.count(func.distinct(ViolationCleaned.junction_name)),
        func.count(func.distinct(ViolationCleaned.vehicle_type_raw)),
        func.count(func.distinct(ViolationCleaned.effective_vehicle_type)),
        func.count(func.distinct(ViolationCleaned.anonymized_vehicle_id)),
        func.count(func.distinct(ViolationCleaned.device_id)),
        func.count(func.distinct(ViolationCleaned.created_by_id)),
        func.min(ViolationCleaned.created_datetime_utc),
        func.max(ViolationCleaned.created_datetime_utc),
        func.min(ViolationCleaned.created_datetime_ist),
        func.max(ViolationCleaned.created_datetime_ist),
        func.avg(ViolationCleaned.evidence_confidence_score),
        func.avg(ViolationCleaned.vehicle_obstruction_score),
        func.avg(ViolationCleaned.violation_severity_score),
        func.count(ViolationCleaned.id).filter(ViolationCleaned.violation_count > 1),
        func.count(ViolationCleaned.id).filter(ViolationCleaned.violation_count <= 1),
    ).filter(ViolationCleaned.dataset_id == dataset_id).one()

    vehicle_correction_count = _flag_count(db, dataset_id, "vehicle_type_corrected")
    duplicate_count = _flag_count(db, dataset_id, "possible_duplicate")
    missing_timestamp_count = _flag_count(db, dataset_id, "missing_timestamp") + _flag_count(db, dataset_id, "invalid_timestamp")
    missing_vehicle_count = _flag_count(db, dataset_id, "missing_vehicle_type")
    missing_violation_count = _flag_count(db, dataset_id, "missing_violation_type")
    invalid_coordinate_count = _flag_count(db, dataset_id, "missing_coordinate") + _flag_count(db, dataset_id, "invalid_coordinate")

    summary_json = {
        "validation_summary": validation_summary,
        "time_window_summary": time_window_summary,
        "hourly_summary": hourly_summary,
        "day_of_week_summary": day_of_week_summary,
        "vehicle_type_summary": vehicle_type_summary,
        "violation_type_summary": violation_type_summary,
        "quality_issue_summary": quality_issue_summary,
        "top_police_stations": _top_rows(db, ViolationCleaned, ViolationCleaned.police_station, dataset_id),
        "top_junctions": _top_rows(db, ViolationCleaned, ViolationCleaned.junction_name, dataset_id),
    }

    existing = db.query(DatasetProcessingSummary).filter(DatasetProcessingSummary.dataset_id == dataset_id).one_or_none()
    if existing:
        db.delete(existing)
        db.flush()

    summary = DatasetProcessingSummary(
        dataset_id=dataset_id,
        total_rows=total_rows,
        processed_rows=processed_rows,
        cleaned_rows=cleaned_rows,
        invalid_rows=invalid_rows,
        records_with_valid_coordinates=int(aggregates[0] or 0),
        records_with_invalid_coordinates=invalid_coordinate_count,
        records_with_missing_timestamp=missing_timestamp_count,
        records_with_missing_vehicle_type=missing_vehicle_count,
        records_with_missing_violation_type=missing_violation_count,
        date_min_utc=aggregates[10],
        date_max_utc=aggregates[11],
        date_min_ist=aggregates[12],
        date_max_ist=aggregates[13],
        named_junction_records=int(aggregates[1] or 0),
        no_junction_records=int(aggregates[2] or 0),
        unique_police_stations=int(aggregates[3] or 0),
        unique_junctions=int(aggregates[4] or 0),
        unique_vehicle_types=int(aggregates[5] or 0),
        unique_effective_vehicle_types=int(aggregates[6] or 0),
        unique_anonymized_vehicles=int(aggregates[7] or 0),
        unique_devices=int(aggregates[8] or 0),
        unique_created_by_users=int(aggregates[9] or 0),
        approved_records=validation_summary.get("approved", 0),
        rejected_records=validation_summary.get("rejected", 0),
        unvalidated_records=validation_summary.get("unvalidated", 0),
        duplicate_records=duplicate_count,
        processing_records=validation_summary.get("processing", 0),
        scita_sent_records=_count_by(db, ViolationCleaned, ViolationCleaned.scita_status_normalized, dataset_id).get("scita_sent", 0),
        scita_not_sent_records=_count_by(db, ViolationCleaned, ViolationCleaned.scita_status_normalized, dataset_id).get("scita_not_sent", 0),
        scita_unknown_records=_count_by(db, ViolationCleaned, ViolationCleaned.scita_status_normalized, dataset_id).get("scita_unknown", 0),
        multi_violation_records=int(aggregates[17] or 0),
        single_violation_records=int(aggregates[18] or 0),
        vehicle_type_correction_count=vehicle_correction_count,
        vehicle_type_correction_rate=_round(vehicle_correction_count / cleaned_rows if cleaned_rows else 0),
        average_evidence_confidence=_round(aggregates[14]),
        average_vehicle_obstruction=_round(aggregates[15]),
        average_violation_severity=_round(aggregates[16]),
        summary_json=summary_json,
    )
    db.add(summary)
    db.flush()
    return summary


def get_processing_summary(db: Session, dataset_id: UUID) -> ProcessingSummaryResponse:
    ensure_database_available(db)
    summary = db.query(DatasetProcessingSummary).filter(DatasetProcessingSummary.dataset_id == dataset_id).one_or_none()
    if summary is None:
        raise HTTPException(status_code=404, detail="Processing summary not found for dataset.")
    return ProcessingSummaryResponse.model_validate(summary, from_attributes=True)


def get_validation_summary(db: Session, dataset_id: UUID) -> ValidationSummaryResponse:
    summary = get_processing_summary(db, dataset_id)
    return ValidationSummaryResponse(
        dataset_id=dataset_id,
        validation_summary=(summary.summary_json or {}).get("validation_summary", {}),
        average_evidence_confidence=summary.average_evidence_confidence,
        approved_records=summary.approved_records,
        rejected_records=summary.rejected_records,
        unvalidated_records=summary.unvalidated_records,
        duplicate_records=summary.duplicate_records,
        processing_records=summary.processing_records,
    )


def get_vehicle_summary(db: Session, dataset_id: UUID) -> VehicleSummaryResponse:
    ensure_database_available(db)
    correction_count = _flag_count(db, dataset_id, "vehicle_type_corrected")
    total = db.query(func.count(ViolationCleaned.id)).filter(ViolationCleaned.dataset_id == dataset_id).scalar() or 0
    updated_available = (
        db.query(func.count(ViolationCleaned.id))
        .filter(ViolationCleaned.dataset_id == dataset_id, ViolationCleaned.updated_vehicle_type_raw.isnot(None))
        .scalar()
        or 0
    )
    obstruction_rows = (
        db.query(ViolationCleaned.effective_vehicle_type, func.avg(ViolationCleaned.vehicle_obstruction_score))
        .filter(ViolationCleaned.dataset_id == dataset_id)
        .group_by(ViolationCleaned.effective_vehicle_type)
        .all()
    )
    average_obstruction = (
        db.query(func.avg(ViolationCleaned.vehicle_obstruction_score))
        .filter(ViolationCleaned.dataset_id == dataset_id)
        .scalar()
        or 0
    )
    return VehicleSummaryResponse(
        dataset_id=dataset_id,
        raw_vehicle_type_counts=_count_by(db, ViolationCleaned, ViolationCleaned.vehicle_type_raw, dataset_id),
        effective_vehicle_type_counts=_count_by(db, ViolationCleaned, ViolationCleaned.effective_vehicle_type, dataset_id),
        updated_vehicle_type_available=int(updated_available),
        vehicle_type_correction_count=correction_count,
        vehicle_type_correction_rate=_round(correction_count / total if total else 0),
        average_obstruction_score=_round(average_obstruction),
        obstruction_score_by_vehicle_type={str(name): _round(value) for name, value in obstruction_rows},
    )


def get_violation_summary(db: Session, dataset_id: UUID) -> ViolationSummaryResponse:
    ensure_database_available(db)
    single = (
        db.query(func.count(ViolationCleaned.id))
        .filter(ViolationCleaned.dataset_id == dataset_id, ViolationCleaned.violation_count <= 1)
        .scalar()
        or 0
    )
    multi = (
        db.query(func.count(ViolationCleaned.id))
        .filter(ViolationCleaned.dataset_id == dataset_id, ViolationCleaned.violation_count > 1)
        .scalar()
        or 0
    )
    severity_rows = (
        db.query(
            func.count(ViolationCleaned.id).filter(ViolationCleaned.violation_severity_score <= 1.1),
            func.count(ViolationCleaned.id).filter(
                ViolationCleaned.violation_severity_score > 1.1,
                ViolationCleaned.violation_severity_score <= 2.0,
            ),
            func.count(ViolationCleaned.id).filter(
                ViolationCleaned.violation_severity_score > 2.0,
                ViolationCleaned.violation_severity_score <= 2.6,
            ),
            func.count(ViolationCleaned.id).filter(ViolationCleaned.violation_severity_score > 2.6),
        )
        .filter(ViolationCleaned.dataset_id == dataset_id)
        .one()
    )
    top_combinations = _top_rows(db, ViolationCleaned, ViolationCleaned.violation_type_raw, dataset_id)
    return ViolationSummaryResponse(
        dataset_id=dataset_id,
        normalized_violation_counts=_count_by(db, ViolationExploded, ViolationExploded.normalized_violation_type, dataset_id),
        severity_distribution={
            "low": int(severity_rows[0] or 0),
            "moderate": int(severity_rows[1] or 0),
            "high": int(severity_rows[2] or 0),
            "critical": int(severity_rows[3] or 0),
        },
        single_violation_records=int(single),
        multi_violation_records=int(multi),
        top_violation_combinations=top_combinations,
    )


def get_time_summary(db: Session, dataset_id: UUID) -> TimeSummaryResponse:
    ensure_database_available(db)
    return TimeSummaryResponse(
        dataset_id=dataset_id,
        hourly_records=_count_by(db, ViolationCleaned, ViolationCleaned.created_hour, dataset_id),
        time_window_records=_count_by(db, ViolationCleaned, ViolationCleaned.time_window, dataset_id),
        day_of_week_records=_count_by(db, ViolationCleaned, ViolationCleaned.day_name, dataset_id),
        monthly_records=_count_by(db, ViolationCleaned, ViolationCleaned.month, dataset_id),
    )
