from __future__ import annotations

from typing import Any

from app.models.spatial_hotspot import SpatialHotspot
from app.utils.prediction_math import clamp


def forecast_record_count(feature: dict[str, Any], hotspot: SpatialHotspot) -> tuple[float, dict[str, float]]:
    avg_7 = float(feature.get("avg_records_7d") or 0)
    avg_14 = float(feature.get("avg_records_14d") or 0)
    avg_28 = float(feature.get("avg_records_28d") or 0)
    same_weekday = float(feature.get("same_weekday_avg_4w") or 0)
    trend_multiplier = avg_7 / max(avg_28, 0.1)
    clamped_trend = clamp(trend_multiplier, 0.5, 1.5)
    trend_adjusted_7d = avg_7 * clamped_trend
    long_term_baseline = float(hotspot.records_per_active_day or 0)
    predicted = (
        0.35 * avg_7
        + 0.20 * avg_14
        + 0.15 * same_weekday
        + 0.15 * avg_28
        + 0.10 * trend_adjusted_7d
        + 0.05 * long_term_baseline
    )
    active_28 = int(feature.get("active_days_prev_28d") or 0)
    active_14 = int(feature.get("active_days_prev_14d") or 0)
    active_7 = int(feature.get("active_days_prev_7d") or 0)
    sparse_multiplier = 1.0
    if active_28 == 0:
        sparse_multiplier = 0.35
    elif active_14 == 0:
        sparse_multiplier = 0.55
    elif active_7 == 0:
        sparse_multiplier = 0.75
    predicted *= sparse_multiplier
    cap = max(long_term_baseline * 3, avg_28 * 4, 10)
    predicted = min(max(0.0, predicted), cap)
    return round(predicted, 4), {
        "avg_records_7d": round(avg_7, 4),
        "avg_records_14d": round(avg_14, 4),
        "same_weekday_avg_4w": round(same_weekday, 4),
        "avg_records_28d": round(avg_28, 4),
        "trend_adjusted_7d": round(trend_adjusted_7d, 4),
        "long_term_baseline": round(long_term_baseline, 4),
        "sparse_multiplier": sparse_multiplier,
        "prediction_cap": round(cap, 4),
    }
