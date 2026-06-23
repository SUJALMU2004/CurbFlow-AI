from __future__ import annotations

import math
import re
from typing import Any, Mapping

NULL_STRINGS = {"", "nan", "none", "null", "na", "n/a", "-", "unknown", "<null>"}


def is_blank(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    return str(value).strip().lower() in NULL_STRINGS


def clean_text(value: Any) -> str | None:
    if is_blank(value):
        return None
    text = str(value).strip()
    return re.sub(r"\s+", " ", text)


def normalize_key(value: Any) -> str:
    if is_blank(value):
        return ""
    text = str(value).strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return re.sub(r"_+", "_", text).strip("_")


def normalize_column_name(column_name: Any) -> str:
    return normalize_key(column_name)


def normalize_columns(row: Mapping[str, Any]) -> dict[str, Any]:
    return {normalize_column_name(key): value for key, value in row.items()}


def get_column_value(row: Mapping[str, Any], possible_names: list[str], default: Any = None) -> Any:
    for name in possible_names:
        normalized = normalize_column_name(name)
        if normalized in row:
            return row[normalized]
    return default


VEHICLE_TYPE_MAP = {
    "scooter": "scooter",
    "scooty": "scooter",
    "moped": "scooter",
    "two_wheeler": "motorcycle",
    "2_wheeler": "motorcycle",
    "bike": "motorcycle",
    "motor_cycle": "motorcycle",
    "motorcycle": "motorcycle",
    "car": "car",
    "cab": "car",
    "taxi": "car",
    "jeep": "car",
    "auto": "passenger_auto",
    "passenger_auto": "passenger_auto",
    "goods_auto": "goods_auto",
    "maxi_cab": "maxi_cab",
    "lgv": "lgv",
    "light_goods_vehicle": "lgv",
    "tempo": "lgv",
    "hgv": "hgv",
    "heavy_goods_vehicle": "hgv",
    "tanker": "hgv",
    "tractor": "hgv",
    "lorry": "lorry",
    "truck": "lorry",
    "lorry_goods_vehicle": "lorry",
    "mini_lorry": "lorry",
    "bus": "bus",
    "private_bus": "bus",
    "bus_bmtc_ksrtc": "bus",
    "tourist_bus": "bus",
    "school_vehicle": "bus",
    "factory_bus": "bus",
    "bicycle": "bicycle",
    "cycle": "bicycle",
    "van": "van",
    "others": "unknown",
}


def normalize_vehicle_type(value: Any) -> str:
    key = normalize_key(value)
    if key in NULL_STRINGS or key == "":
        return "unknown"
    return VEHICLE_TYPE_MAP.get(key, "unknown")


def effective_vehicle_type(vehicle_type: Any, updated_vehicle_type: Any) -> tuple[str, bool]:
    raw_normalized = normalize_vehicle_type(vehicle_type)
    updated_normalized = normalize_vehicle_type(updated_vehicle_type)
    if updated_normalized != "unknown":
        return updated_normalized, updated_normalized != raw_normalized
    return raw_normalized, False


VALIDATION_STATUS_MAP = {
    "approved": "approved",
    "processing": "processing",
    "created1": "created1",
    "unvalidated": "unvalidated",
    "duplicate": "duplicate",
    "rejected": "rejected",
}


def normalize_validation_status(value: Any) -> str:
    if is_blank(value):
        return "unvalidated"
    return VALIDATION_STATUS_MAP.get(normalize_key(value), "unknown")


def normalize_scita_status(value: Any) -> tuple[bool | None, str]:
    if is_blank(value):
        return None, "scita_unknown"
    key = normalize_key(value)
    if key in {"true", "yes", "y", "1"}:
        return True, "scita_sent"
    if key in {"false", "no", "n", "0"}:
        return False, "scita_not_sent"
    return None, "scita_unknown"


NO_JUNCTION_VALUES = {"no_junction", "null", "none", "unknown", "", "na", "n_a"}


def classify_junction(junction_name: Any) -> tuple[bool, str]:
    key = normalize_key(junction_name)
    if key in NO_JUNCTION_VALUES:
        return False, "road_segment_candidate"
    return True, "junction"

