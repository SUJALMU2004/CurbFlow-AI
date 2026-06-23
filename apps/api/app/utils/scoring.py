from __future__ import annotations

from statistics import mean

VEHICLE_OBSTRUCTION_SCORES = {
    "bicycle": 0.6,
    "scooter": 1.0,
    "motorcycle": 1.0,
    "passenger_auto": 1.8,
    "car": 2.0,
    "goods_auto": 2.2,
    "maxi_cab": 2.5,
    "van": 2.5,
    "lgv": 3.0,
    "hgv": 4.0,
    "lorry": 4.0,
    "bus": 4.5,
    "unknown": 1.5,
}

VIOLATION_SEVERITY_SCORES = {
    "defective_number_plate": 0.6,
    "wrong_parking": 1.0,
    "no_parking": 1.1,
    "parking_on_footpath": 1.7,
    "parking_near_sensitive_zone": 2.0,
    "parking_in_main_road": 2.2,
    "parking_near_road_crossing": 2.5,
    "parking_near_signal_zebra": 2.6,
    "double_parking": 2.8,
    "other": 1.0,
}

EVIDENCE_CONFIDENCE_SCORES = {
    "approved": 1.0,
    "processing": 0.65,
    "created1": 0.60,
    "unvalidated": 0.50,
    "duplicate": 0.25,
    "rejected": 0.0,
    "unknown": 0.40,
}


def vehicle_obstruction_score(effective_vehicle_type: str) -> float:
    return VEHICLE_OBSTRUCTION_SCORES.get(effective_vehicle_type, VEHICLE_OBSTRUCTION_SCORES["unknown"])


def violation_severity_weight(normalized_violation: str) -> float:
    return VIOLATION_SEVERITY_SCORES.get(normalized_violation, VIOLATION_SEVERITY_SCORES["other"])


def violation_category(normalized_violation: str) -> str:
    if normalized_violation == "defective_number_plate":
        return "number_plate"
    if normalized_violation == "other":
        return "other"
    return "parking"


def primary_violation(normalized_violations: list[str]) -> str:
    if not normalized_violations:
        return "other"
    return max(normalized_violations, key=violation_severity_weight)


def multi_violation_complexity(normalized_violations: list[str]) -> float:
    if not normalized_violations:
        return 0.0
    severities = [violation_severity_weight(value) for value in normalized_violations]
    return round(len(normalized_violations) * mean(severities), 4)


def evidence_confidence_score(validation_status: str) -> float:
    return EVIDENCE_CONFIDENCE_SCORES.get(validation_status, EVIDENCE_CONFIDENCE_SCORES["unknown"])

