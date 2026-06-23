from __future__ import annotations

import uuid
from collections import defaultdict
from typing import Any

from app.utils.prediction_math import safe_divide

UNASSIGNED_STATION = "Unassigned Station"
DEFAULT_TIME_WINDOW = "morning_peak"


def create_planning_units(
    selected_candidates: list[dict[str, Any]],
    planning_units: int,
    max_items_per_unit: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    grouped_items: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for item in selected_candidates:
        station = _normalized_station(item)
        time_window = _normalized_time_window(item)
        item["police_station"] = station
        item["recommended_time_window"] = time_window
        item["recommended_time_window_label"] = _time_window_label(item, time_window)
        grouped_items[(station, time_window)].append(item)

    candidate_units: list[dict[str, Any]] = []
    for (station, time_window), items in grouped_items.items():
        sorted_items = sorted(items, key=_item_sort_key)
        for chunk_start in range(0, len(sorted_items), max_items_per_unit):
            chunk_items = sorted_items[chunk_start : chunk_start + max_items_per_unit]
            candidate_units.append(_unit_chunk(station, time_window, chunk_items))

    active_units = sorted(candidate_units, key=_unit_sort_key)[:planning_units]
    final_items: list[dict[str, Any]] = []
    sequence = 1
    for unit_number, unit in enumerate(active_units, start=1):
        unit["id"] = uuid.uuid4()
        unit["unit_number"] = unit_number
        unit["unit_label"] = f"Unit {unit_number} - {unit['police_station']} - {unit['recommended_time_window_label']}"
        for rank, item in enumerate(unit["items"], start=1):
            item["plan_unit_id"] = unit["id"]
            item["unit_number"] = unit_number
            item["unit_label"] = unit["unit_label"]
            item["rank_within_unit"] = rank
            item["sequence_order"] = sequence
            sequence += 1
            final_items.append(item)
    final_items.sort(key=lambda item: int(item["sequence_order"]))
    return active_units, final_items


def _normalized_station(item: dict[str, Any]) -> str:
    value = getattr(item["prediction"], "police_station", None)
    return value.strip() if isinstance(value, str) and value.strip() else UNASSIGNED_STATION


def _normalized_time_window(item: dict[str, Any]) -> str:
    value = item.get("recommended_time_window")
    return value.strip() if isinstance(value, str) and value.strip() else DEFAULT_TIME_WINDOW


def _time_window_label(item: dict[str, Any], time_window: str) -> str:
    value = item.get("recommended_time_window_label")
    return value.strip() if isinstance(value, str) and value.strip() else time_window.replace("_", " ").title()


def _item_sort_key(item: dict[str, Any]) -> tuple[float, float, float, float, str]:
    prediction = item["prediction"]
    return (
        -float(item.get("eps_score") or 0),
        -float(getattr(prediction, "pics_f_score", 0) or 0),
        -float(getattr(prediction, "predicted_record_count", 0) or 0),
        -float(getattr(prediction, "confidence_score", 0) or 0),
        str(getattr(prediction, "display_name", "")),
    )


def _unit_sort_key(unit: dict[str, Any]) -> tuple[float, float, float, str]:
    label = f"{unit['police_station']} - {unit['recommended_time_window_label']}"
    return (
        -float(unit["total_eps"]),
        -float(unit["predicted_records_covered"]),
        -float(unit["average_confidence"]),
        label,
    )


def _unit_chunk(station: str, time_window: str, items: list[dict[str, Any]]) -> dict[str, Any]:
    item_count = len(items)
    total_eps = sum(float(item["eps_score"]) for item in items)
    predicted_records = sum(float(item["prediction"].predicted_record_count or 0) for item in items)
    average_eps = safe_divide(total_eps, item_count)
    average_pics_f = safe_divide(sum(float(item["prediction"].pics_f_score or 0) for item in items), item_count)
    average_confidence = safe_divide(sum(float(item["prediction"].confidence_score or 0) for item in items), item_count)
    label = next((item["recommended_time_window_label"] for item in items if item["recommended_time_window"] == time_window), None)
    label = label or (items[0]["recommended_time_window_label"] if items else time_window)
    return {
        "police_station": station,
        "recommended_time_window": time_window,
        "recommended_time_window_label": label,
        "item_count": item_count,
        "predicted_records_covered": round(predicted_records, 4),
        "total_eps": round(total_eps, 4),
        "average_eps": round(average_eps, 4),
        "average_pics_f": round(average_pics_f, 4),
        "average_confidence": round(average_confidence, 4),
        "top_zone_names": [item["prediction"].display_name for item in items[:3]],
        "items": items,
    }
