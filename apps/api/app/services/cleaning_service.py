from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import UUID, uuid4

from app.utils.geo_utils import location_quality_score, parse_coordinates
from app.utils.hash_utils import stable_record_hash
from app.utils.normalization import (
    classify_junction,
    clean_text,
    effective_vehicle_type,
    get_column_value,
    is_blank,
    normalize_key,
    normalize_scita_status,
    normalize_validation_status,
    normalize_vehicle_type,
)
from app.utils.scoring import (
    evidence_confidence_score,
    multi_violation_complexity,
    primary_violation,
    vehicle_obstruction_score,
    violation_category,
    violation_severity_weight,
)
from app.utils.time_utils import parse_datetime_features
from app.utils.violation_parser import parse_violation_types


@dataclass
class CleanedRowResult:
    cleaned_record: dict[str, Any]
    exploded_violations: list[dict[str, Any]]
    quality_issues: list[dict[str, Any]]


def _issue(
    dataset_id: UUID,
    cleaned_record_id: UUID | None,
    source_row_number: int,
    issue_type: str,
    severity: str,
    message: str,
    field_name: str | None = None,
    raw_value: Any = None,
) -> dict[str, Any]:
    raw = None if raw_value is None else str(raw_value)[:500]
    return {
        "id": uuid4(),
        "dataset_id": dataset_id,
        "cleaned_record_id": cleaned_record_id,
        "source_row_number": source_row_number,
        "issue_type": issue_type,
        "issue_severity": severity,
        "issue_message": message,
        "field_name": field_name,
        "raw_value": raw,
    }


def build_cleaned_row(dataset_id: UUID, source_row_number: int, row: dict[str, Any]) -> CleanedRowResult:
    cleaned_id = uuid4()
    flags: list[str] = []
    issues: list[dict[str, Any]] = []

    raw_reference_id = clean_text(get_column_value(row, ["id"]))
    created_datetime_raw = get_column_value(row, ["created_datetime", "created_at", "timestamp"])
    time_features, timestamp_issue = parse_datetime_features(created_datetime_raw)
    if timestamp_issue:
        flags.append(timestamp_issue)
        issues.append(
            _issue(
                dataset_id,
                cleaned_id,
                source_row_number,
                timestamp_issue,
                "high",
                "Created timestamp is missing or invalid.",
                "created_datetime",
                created_datetime_raw,
            )
        )

    latitude_raw = get_column_value(row, ["latitude", "lat"])
    longitude_raw = get_column_value(row, ["longitude", "lon", "lng"])
    coordinates = parse_coordinates(latitude_raw, longitude_raw)
    if coordinates.has_missing:
        flags.append("missing_coordinate")
        issues.append(
            _issue(
                dataset_id,
                cleaned_id,
                source_row_number,
                "missing_coordinate",
                "medium",
                "Latitude or longitude is missing.",
                "latitude_longitude",
                f"{latitude_raw},{longitude_raw}",
            )
        )
    if coordinates.parse_failed or (not coordinates.has_missing and not coordinates.is_valid_india):
        flags.append("invalid_coordinate")
        issues.append(
            _issue(
                dataset_id,
                cleaned_id,
                source_row_number,
                "invalid_coordinate",
                "high",
                "Latitude or longitude is outside the broad India range or could not be parsed.",
                "latitude_longitude",
                f"{latitude_raw},{longitude_raw}",
            )
        )
    elif coordinates.is_valid_india and not coordinates.is_within_bengaluru_soft_bounds:
        flags.append("outside_bengaluru_soft_bounds")
        issues.append(
            _issue(
                dataset_id,
                cleaned_id,
                source_row_number,
                "outside_bengaluru_soft_bounds",
                "low",
                "Coordinate is valid but outside Bengaluru soft bounds.",
                "latitude_longitude",
                f"{latitude_raw},{longitude_raw}",
            )
        )

    location_text = clean_text(get_column_value(row, ["location", "location_text"]))
    if location_text is None:
        flags.append("missing_location_text")
        issues.append(
            _issue(
                dataset_id,
                cleaned_id,
                source_row_number,
                "missing_location_text",
                "low",
                "Location text is missing.",
                "location",
                get_column_value(row, ["location", "location_text"]),
            )
        )

    police_station = clean_text(get_column_value(row, ["police_station", "station"]))
    if police_station is None:
        flags.append("missing_police_station")
        issues.append(
            _issue(
                dataset_id,
                cleaned_id,
                source_row_number,
                "missing_police_station",
                "medium",
                "Police station is missing.",
                "police_station",
                get_column_value(row, ["police_station", "station"]),
            )
        )

    junction_name = clean_text(get_column_value(row, ["junction_name", "junction"]))
    is_named_junction, hotspot_seed_type = classify_junction(junction_name)
    if not is_named_junction:
        flags.append("no_junction")

    vehicle_type_raw = clean_text(get_column_value(row, ["vehicle_type"]))
    updated_vehicle_type_raw = clean_text(get_column_value(row, ["updated_vehicle_type"]))
    effective_type, vehicle_corrected = effective_vehicle_type(vehicle_type_raw, updated_vehicle_type_raw)
    if is_blank(vehicle_type_raw) and is_blank(updated_vehicle_type_raw):
        flags.append("missing_vehicle_type")
        issues.append(
            _issue(
                dataset_id,
                cleaned_id,
                source_row_number,
                "missing_vehicle_type",
                "medium",
                "Vehicle type is missing.",
                "vehicle_type",
                vehicle_type_raw,
            )
        )
    elif effective_type == "unknown":
        flags.append("unknown_vehicle_type")
        issues.append(
            _issue(
                dataset_id,
                cleaned_id,
                source_row_number,
                "unknown_vehicle_type",
                "low",
                "Vehicle type could not be normalized.",
                "vehicle_type",
                updated_vehicle_type_raw or vehicle_type_raw,
            )
        )
    if vehicle_corrected:
        flags.append("vehicle_type_corrected")

    violation_type_raw = clean_text(get_column_value(row, ["violation_type"]))
    parsed_violations = parse_violation_types(violation_type_raw)
    if is_blank(violation_type_raw):
        flags.append("missing_violation_type")
        issues.append(
            _issue(
                dataset_id,
                cleaned_id,
                source_row_number,
                "missing_violation_type",
                "medium",
                "Violation type is missing.",
                "violation_type",
                violation_type_raw,
            )
        )
    if any(item.is_unknown for item in parsed_violations) and not is_blank(violation_type_raw):
        flags.append("unknown_violation_type")
        issues.append(
            _issue(
                dataset_id,
                cleaned_id,
                source_row_number,
                "unknown_violation_type",
                "low",
                "One or more violation values were mapped to other.",
                "violation_type",
                violation_type_raw,
            )
        )
    normalized_violations = [item.normalized for item in parsed_violations]
    if len(normalized_violations) > 1:
        flags.append("multi_violation")
    primary = primary_violation(normalized_violations)

    validation_raw = get_column_value(row, ["validation_status"])
    validation_status = normalize_validation_status(validation_raw)
    if validation_status == "unknown":
        flags.append("unknown_validation_status")
        issues.append(
            _issue(
                dataset_id,
                cleaned_id,
                source_row_number,
                "unknown_validation_status",
                "low",
                "Validation status is unknown.",
                "validation_status",
                validation_raw,
            )
        )
    if validation_status == "unvalidated":
        flags.append("unvalidated_record")
    if validation_status == "rejected":
        flags.append("rejected_record")
        issues.append(
            _issue(
                dataset_id,
                cleaned_id,
                source_row_number,
                "rejected_record",
                "medium",
                "Record validation status is rejected.",
                "validation_status",
                validation_raw,
            )
        )
    if validation_status == "duplicate":
        flags.append("duplicate_status_record")
        issues.append(
            _issue(
                dataset_id,
                cleaned_id,
                source_row_number,
                "duplicate_status_record",
                "low",
                "Record validation status is duplicate.",
                "validation_status",
                validation_raw,
            )
        )

    data_sent_to_scita, scita_status_normalized = normalize_scita_status(get_column_value(row, ["data_sent_to_scita"]))
    device_id = clean_text(get_column_value(row, ["device_id"]))
    created_by_id = clean_text(get_column_value(row, ["created_by_id"]))
    anonymized_vehicle_id = clean_text(get_column_value(row, ["updated_vehicle_number"])) or clean_text(
        get_column_value(row, ["vehicle_number"])
    )

    record_hash = stable_record_hash(
        [
            created_datetime_raw,
            latitude_raw,
            longitude_raw,
            anonymized_vehicle_id,
            violation_type_raw,
            police_station,
            device_id,
        ]
    )

    vehicle_score = vehicle_obstruction_score(effective_type)
    violation_score = violation_severity_weight(primary)
    evidence_score = evidence_confidence_score(validation_status)
    location_score = location_quality_score(coordinates.latitude, coordinates.longitude, location_text)

    cleaned_record = {
        "id": cleaned_id,
        "dataset_id": dataset_id,
        "source_row_number": source_row_number,
        "record_hash": record_hash,
        "raw_reference_id": raw_reference_id,
        **time_features,
        "latitude": coordinates.latitude,
        "longitude": coordinates.longitude,
        "police_station": police_station,
        "junction_name": junction_name,
        "is_named_junction": is_named_junction,
        "hotspot_seed_type": hotspot_seed_type,
        "location_text": location_text,
        "normalized_location_text": normalize_key(location_text),
        "vehicle_type_raw": vehicle_type_raw,
        "updated_vehicle_type_raw": updated_vehicle_type_raw,
        "effective_vehicle_type": effective_type,
        "vehicle_obstruction_score": vehicle_score,
        "violation_type_raw": violation_type_raw,
        "violation_count": len(normalized_violations),
        "primary_violation": primary,
        "violation_severity_score": violation_score,
        "multi_violation_complexity": multi_violation_complexity(normalized_violations),
        "validation_status": validation_status,
        "evidence_confidence_score": evidence_score,
        "data_sent_to_scita": data_sent_to_scita,
        "scita_status_normalized": scita_status_normalized,
        "device_id": device_id,
        "created_by_id": created_by_id,
        "anonymized_vehicle_id": anonymized_vehicle_id,
        "location_quality_score": location_score,
        "data_quality_flags": sorted(set(flags)),
    }

    exploded_violations = [
        {
            "id": uuid4(),
            "dataset_id": dataset_id,
            "cleaned_record_id": cleaned_id,
            "source_row_number": source_row_number,
            "violation_type": item.raw_value,
            "normalized_violation_type": item.normalized,
            "violation_severity_weight": violation_severity_weight(item.normalized),
            "violation_category": violation_category(item.normalized),
            "created_datetime_ist": time_features["created_datetime_ist"],
            "created_date": time_features["created_date"],
            "created_hour": time_features["created_hour"],
            "time_window": time_features["time_window"],
            "police_station": police_station,
            "junction_name": junction_name,
            "is_named_junction": is_named_junction,
            "latitude": coordinates.latitude,
            "longitude": coordinates.longitude,
        }
        for item in parsed_violations
    ]

    return CleanedRowResult(
        cleaned_record=cleaned_record,
        exploded_violations=exploded_violations,
        quality_issues=issues,
    )

