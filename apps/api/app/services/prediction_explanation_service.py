from __future__ import annotations

from typing import Any

from app.models.spatial_hotspot import SpatialHotspot


def build_prediction_explanation(
    feature: dict[str, Any],
    hotspot: SpatialHotspot,
    risk_level: str,
    predicted_count: float,
    score_breakdown: dict[str, float],
    confidence_score: float,
    confidence_reasons: list[str],
    peak_windows: list[dict[str, Any]],
    type_median_count: float,
) -> tuple[dict[str, Any], str]:
    top_window = peak_windows[0] if peak_windows else {"window": None, "label": "Unknown", "probability": 0}
    factors: list[str] = []
    if predicted_count > type_median_count:
        factors.append("recent_activity_high")
    if float(hotspot.baseline_risk_score or 0) >= 70:
        factors.append("baseline_risk_high")
    if float(feature.get("recent_trend_7_vs_28") or 1) >= 1.2:
        factors.append("trend_increasing")
    if top_window["window"] == "morning_peak" and float(top_window["probability"]) >= 0.35:
        factors.append("morning_peak_dominant")
    if top_window["window"] == "evening" and float(top_window["probability"]) >= 0.35:
        factors.append("evening_peak_dominant")
    if score_breakdown.get("obstruction_component", 0) >= 0.65:
        factors.append("obstruction_high")
    if score_breakdown.get("severity_component", 0) >= 0.65:
        factors.append("severity_high")
    if hotspot.hotspot_type == "hidden_grid":
        factors.append("hidden_bottleneck")
    if score_breakdown.get("evidence_component", 0) >= 0.75:
        factors.append("evidence_strong")
    if confidence_score < 40 and int(feature.get("active_days_prev_14d") or 0) <= 2:
        factors.append("confidence_low_sparse")
    limitations = list(dict.fromkeys(confidence_reasons))
    zone_type = "hidden non-junction segment" if hotspot.hotspot_type == "hidden_grid" else "known junction"
    summary = (
        f"Predicted {risk_level} risk for this {zone_type} due to "
        f"{_factor_phrase(factors)}."
    )
    if limitations:
        summary += " Prediction confidence is limited by " + ", ".join(limitations).replace("_", " ") + "."
    explanation = {
        "top_factors": factors,
        "risk_drivers": {
            "predicted_count": "above average for this hotspot type" if predicted_count > type_median_count else "near or below type median",
            "trend": "recent 7-day activity is higher than 28-day average"
            if float(feature.get("recent_trend_7_vs_28") or 1) >= 1.2
            else "recent trend is stable or declining",
            "peak_window": f"{top_window['label']} is the most likely pressure window",
            "obstruction": "vehicle mix indicates higher obstruction potential"
            if score_breakdown.get("obstruction_component", 0) >= 0.65
            else "vehicle obstruction component is moderate",
        },
        "limitations": limitations,
        "summary": summary,
    }
    return explanation, summary


def _factor_phrase(factors: list[str]) -> str:
    readable = {
        "recent_activity_high": "strong recent activity",
        "baseline_risk_high": "high historical baseline risk",
        "trend_increasing": "rising recent trend",
        "morning_peak_dominant": "recurring morning peak pressure",
        "evening_peak_dominant": "recurring evening pressure",
        "obstruction_high": "high obstruction potential",
        "severity_high": "higher violation severity",
        "hidden_bottleneck": "hidden bottleneck visibility",
        "evidence_strong": "strong evidence confidence",
    }
    phrases = [readable[factor] for factor in factors if factor in readable]
    return ", ".join(phrases[:4]) if phrases else "historical activity and spatial risk signals"
