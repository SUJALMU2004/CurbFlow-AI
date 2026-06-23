from __future__ import annotations

from typing import Any

from app.models.spatial_hotspot import SpatialHotspot
from app.utils.prediction_math import clamp, percentile_rank, risk_level_from_pics_f


def calculate_pics_f(
    feature: dict[str, Any],
    hotspot: SpatialHotspot,
    predicted_count: float,
    same_type_counts: list[float],
    peak_windows: list[dict[str, Any]],
) -> tuple[float, str, dict[str, float]]:
    top_probability = float(peak_windows[0]["probability"]) if peak_windows else 0
    obstruction = float(feature.get("avg_obstruction_28d") or hotspot.avg_vehicle_obstruction or 0)
    severity = float(feature.get("avg_severity_28d") or hotspot.avg_violation_severity or 0)
    evidence = float(feature.get("avg_evidence_28d") or hotspot.avg_evidence_confidence or 0)
    trend = float(feature.get("recent_trend_7_vs_28") or 1)
    breakdown = {
        "forecast_volume_score": clamp(percentile_rank(predicted_count, same_type_counts), 0, 1),
        "baseline_risk_component": clamp(float(hotspot.baseline_risk_score or 0) / 100, 0, 1),
        "trend_component": clamp((trend - 0.5) / 1.0, 0, 1),
        "peak_window_component": clamp(top_probability, 0, 1),
        "obstruction_component": clamp(obstruction / 4.5, 0, 1),
        "severity_component": clamp(severity / 2.8, 0, 1),
        "hidden_visibility_component": 1.0 if hotspot.hotspot_type == "hidden_grid" else 0.3,
        "evidence_component": clamp(evidence, 0, 1),
    }
    score = 100 * (
        0.28 * breakdown["forecast_volume_score"]
        + 0.18 * breakdown["baseline_risk_component"]
        + 0.14 * breakdown["trend_component"]
        + 0.12 * breakdown["peak_window_component"]
        + 0.10 * breakdown["obstruction_component"]
        + 0.08 * breakdown["severity_component"]
        + 0.05 * breakdown["hidden_visibility_component"]
        + 0.05 * breakdown["evidence_component"]
    )
    return round(score, 4), risk_level_from_pics_f(score), {key: round(value, 4) for key, value in breakdown.items()}
