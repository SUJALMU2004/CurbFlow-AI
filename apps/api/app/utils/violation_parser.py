from __future__ import annotations

import ast
import json
from dataclasses import dataclass
from typing import Any

from app.utils.normalization import is_blank, normalize_key


@dataclass(frozen=True)
class ParsedViolation:
    raw_value: str
    normalized: str
    is_unknown: bool


VIOLATION_TYPE_MAP = {
    "wrong_parking": "wrong_parking",
    "no_parking": "no_parking",
    "parking_in_a_main_road": "parking_in_main_road",
    "parking_in_main_road": "parking_in_main_road",
    "parking_on_footpath": "parking_on_footpath",
    "parking_near_bus_stop": "parking_near_sensitive_zone",
    "parking_near_bustop": "parking_near_sensitive_zone",
    "parking_near_school": "parking_near_sensitive_zone",
    "parking_near_hospital": "parking_near_sensitive_zone",
    "parking_near_bustop_school_hospital_etc": "parking_near_sensitive_zone",
    "parking_near_bus_stop_school_hospital": "parking_near_sensitive_zone",
    "parking_near_bus_stop_school_hospital_etc": "parking_near_sensitive_zone",
    "double_parking": "double_parking",
    "parking_opposite_to_another_parked_vehicle": "double_parking",
    "parking_near_road_crossing": "parking_near_road_crossing",
    "road_crossing": "parking_near_road_crossing",
    "parking_near_traffic_light": "parking_near_signal_zebra",
    "parking_near_traffic_light_or_zebra_cross": "parking_near_signal_zebra",
    "zebra_cross": "parking_near_signal_zebra",
    "traffic_light_zebra": "parking_near_signal_zebra",
    "parking_other_than_bus_stop": "no_parking",
    "other": "other",
    "unknown": "other",
}

NON_PARKING_VIOLATION_KEYS = {
    "defective_number_plate",
}


def _split_violation_text(value: Any) -> list[str]:
    if is_blank(value):
        return []
    text = str(value).strip()
    for parser in (json.loads, ast.literal_eval):
        try:
            parsed = parser(text)
            if isinstance(parsed, list):
                return [str(item).strip() for item in parsed if not is_blank(item)]
            if isinstance(parsed, str):
                return [parsed.strip()]
        except Exception:
            continue
    cleaned = text.strip("[]")
    cleaned = cleaned.replace('"', "").replace("'", "")
    return [part.strip() for part in cleaned.split(",") if part.strip()]


def normalize_violation_type(value: Any) -> tuple[str, bool]:
    key = normalize_key(value)
    if key == "":
        return "other", True
    if key in NON_PARKING_VIOLATION_KEYS:
        return "other", True
    mapped = VIOLATION_TYPE_MAP.get(key)
    if mapped:
        return mapped, False
    return "other", True


def parse_violation_types(value: Any) -> list[ParsedViolation]:
    raw_values = _split_violation_text(value)
    if not raw_values:
        return [ParsedViolation(raw_value="", normalized="other", is_unknown=True)]
    parsed: list[ParsedViolation] = []
    for raw_value in raw_values:
        normalized, is_unknown_value = normalize_violation_type(raw_value)
        parsed.append(ParsedViolation(raw_value=raw_value, normalized=normalized, is_unknown=is_unknown_value))
    return parsed or [ParsedViolation(raw_value="", normalized="other", is_unknown=True)]
