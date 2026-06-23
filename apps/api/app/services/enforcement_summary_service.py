from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from app.utils.prediction_math import safe_divide


def summarize_plan(final_items: list[dict[str, Any]], units: list[dict[str, Any]]) -> dict[str, Any]:
    priority_counts = Counter(item["priority_level"] for item in final_items)
    type_counts = Counter(item["prediction"].hotspot_type for item in final_items)
    station_records: dict[str, float] = defaultdict(float)
    time_counts = Counter(item["recommended_time_window"] for item in final_items)
    for item in final_items:
        station_records[item["prediction"].police_station or "Unassigned Station"] += float(item["prediction"].predicted_record_count or 0)
    top_station = max(station_records.items(), key=lambda item: (item[1], item[0]))[0] if station_records else None
    top_time_window = max(time_counts.items(), key=lambda item: (item[1], item[0]))[0] if time_counts else None
    top_time_window_label = None
    if top_time_window:
        for item in final_items:
            if item["recommended_time_window"] == top_time_window:
                top_time_window_label = item["recommended_time_window_label"]
                break

    total = len(final_items)
    predicted_records = sum(float(item["prediction"].predicted_record_count or 0) for item in final_items)
    average_eps = safe_divide(sum(float(item["eps_score"]) for item in final_items), total)
    average_pics_f = safe_divide(sum(float(item["prediction"].pics_f_score or 0) for item in final_items), total)
    average_confidence = safe_divide(sum(float(item["prediction"].confidence_score or 0) for item in final_items), total)
    return {
        "planning_units_created": len(units),
        "total_selected_items": total,
        "junction_items": type_counts["junction"],
        "hidden_grid_items": type_counts["hidden_grid"],
        "urgent_priority_items": priority_counts["urgent_priority"],
        "high_priority_items": priority_counts["high_priority"],
        "priority_watch_items": priority_counts["priority_watch"],
        "monitor_items": priority_counts["monitor"],
        "predicted_records_covered": round(predicted_records, 4),
        "average_eps": round(average_eps, 4),
        "average_pics_f": round(average_pics_f, 4),
        "average_confidence": round(average_confidence, 4),
        "top_police_station": top_station,
        "top_time_window": top_time_window,
        "top_time_window_label": top_time_window_label,
        "summary_json": {
            "priority_summary": dict(priority_counts),
            "station_summary": dict(Counter(item["prediction"].police_station or "Unassigned Station" for item in final_items)),
            "time_window_summary": dict(time_counts),
            "hotspot_type_summary": dict(type_counts),
            "unit_labels": [unit["unit_label"] for unit in units],
        },
    }
