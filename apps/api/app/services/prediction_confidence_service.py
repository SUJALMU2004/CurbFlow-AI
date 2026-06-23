from __future__ import annotations

from datetime import date
from typing import Any

from app.models.spatial_hotspot import SpatialHotspot
from app.utils.prediction_math import clamp, confidence_label_from_score


def calculate_prediction_confidence(
    feature: dict[str, Any],
    hotspot: SpatialHotspot,
    date_min: date,
    prediction_date: date,
    total_dataset_days: int,
) -> tuple[float, str, dict[str, float], list[str]]:
    available_history_days = max((prediction_date - date_min).days, 0)
    avg_7 = float(feature.get("avg_records_7d") or 0)
    avg_28 = float(feature.get("avg_records_28d") or 0)
    evidence = float(feature.get("avg_evidence_28d") or hotspot.avg_evidence_confidence or 0)
    breakdown = {
        "history_depth_score": clamp(available_history_days / 90, 0, 1),
        "recent_activity_score": clamp(float(feature.get("active_days_prev_14d") or 0) / 14, 0, 1),
        "active_days_score": clamp(float(hotspot.active_days or 0) / max(total_dataset_days, 1), 0, 1),
        "evidence_score": clamp(evidence, 0, 1),
        "stability_score": clamp(1 - min(1, abs(avg_7 - avg_28) / max(avg_28, 1)), 0, 1),
    }
    score = 100 * (
        0.30 * breakdown["history_depth_score"]
        + 0.25 * breakdown["recent_activity_score"]
        + 0.20 * breakdown["active_days_score"]
        + 0.15 * breakdown["evidence_score"]
        + 0.10 * breakdown["stability_score"]
    )
    reasons = []
    if breakdown["history_depth_score"] < 0.5:
        reasons.append("sparse_history")
    if breakdown["recent_activity_score"] <= 0.15:
        reasons.append("no_recent_activity")
    if breakdown["stability_score"] < 0.4:
        reasons.append("unstable_recent_trend")
    if breakdown["evidence_score"] < 0.5:
        reasons.append("low_evidence_confidence")
    if breakdown["active_days_score"] < 0.2:
        reasons.append("low_active_day_count")
    return round(score, 4), confidence_label_from_score(score), {key: round(value, 4) for key, value in breakdown.items()}, reasons
