from datetime import timezone

from app.utils.geo_utils import location_quality_score, parse_coordinates
from app.utils.hash_utils import stable_record_hash
from app.utils.normalization import (
    classify_junction,
    effective_vehicle_type,
    normalize_scita_status,
    normalize_validation_status,
    normalize_vehicle_type,
)
from app.utils.scoring import evidence_confidence_score, vehicle_obstruction_score
from app.utils.time_utils import classify_time_window, parse_datetime_features
from app.utils.violation_parser import normalize_violation_type, parse_violation_types


def test_vehicle_normalization_extensions() -> None:
    assert normalize_vehicle_type("MOPED") == "scooter"
    assert normalize_vehicle_type("PRIVATE BUS") == "bus"
    assert normalize_vehicle_type("BUS (BMTC/KSRTC)") == "bus"
    assert normalize_vehicle_type("LORRY/GOODS VEHICLE") == "lorry"
    assert normalize_vehicle_type("TANKER") == "hgv"
    assert normalize_vehicle_type("OTHERS") == "unknown"
    assert vehicle_obstruction_score("van") == 2.5


def test_effective_vehicle_type_prefers_valid_update() -> None:
    assert effective_vehicle_type("CAR", "SCOOTER") == ("scooter", True)
    assert effective_vehicle_type("JEEP", "") == ("car", False)


def test_validation_scita_and_junction_normalization() -> None:
    assert normalize_validation_status("") == "unvalidated"
    assert normalize_validation_status("created1") == "created1"
    assert normalize_validation_status("surprise") == "unknown"
    assert evidence_confidence_score("approved") == 1.0
    assert evidence_confidence_score("duplicate") == 0.25
    assert normalize_scita_status("TRUE") == (True, "scita_sent")
    assert normalize_scita_status("NULL") == (None, "scita_unknown")
    assert classify_junction("No Junction") == (False, "road_segment_candidate")
    assert classify_junction("BTP001 - MG Road") == (True, "junction")


def test_violation_parser_parking_and_non_parking_rules() -> None:
    parsed = parse_violation_types('["PARKING NEAR BUSTOP/SCHOOL/HOSPITAL ETC","NO PARKING"]')
    assert [item.normalized for item in parsed] == ["parking_near_sensitive_zone", "no_parking"]

    normalized, is_unknown = normalize_violation_type("PARKING NEAR TRAFFIC LIGHT OR ZEBRA CROSS")
    assert normalized == "parking_near_signal_zebra"
    assert is_unknown is False

    normalized, is_unknown = normalize_violation_type("DEFECTIVE NUMBER PLATE")
    assert normalized == "other"
    assert is_unknown is True


def test_time_feature_derivation_uses_ist() -> None:
    features, issue = parse_datetime_features("2024-03-10 00:45:00+00")
    assert issue is None
    assert features["created_datetime_utc"].tzinfo == timezone.utc
    assert features["created_hour"] == 6
    assert features["time_window"] == "early_morning"
    assert classify_time_window(18) == ("evening", "Evening, 16-19")


def test_geo_utils_and_hash_stability() -> None:
    coordinates = parse_coordinates("12.9716", "77.5946")
    assert coordinates.is_valid_india is True
    assert coordinates.is_within_bengaluru_soft_bounds is True
    assert location_quality_score(coordinates.latitude, coordinates.longitude, "MG Road") == 1.0

    bad_coordinates = parse_coordinates("bad", "77.5946")
    assert bad_coordinates.parse_failed is True
    assert bad_coordinates.is_valid_india is False

    left = stable_record_hash(["2024-03-10", "12.9716", "77.5946", "KA01AB1001", "NO PARKING"])
    right = stable_record_hash([" 2024-03-10 ", "12.9716", "77.5946", "ka01ab1001", "No Parking"])
    assert left == right
