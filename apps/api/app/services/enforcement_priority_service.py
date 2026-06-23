from __future__ import annotations

from typing import Any

from app.models.hotspot_prediction import HotspotPrediction
from app.utils.enforcement_math import (
    MODE_WEIGHTS,
    clamp,
    percentile_rank,
    priority_label_from_level,
    priority_level_from_eps,
)
from app.utils.time_window_labels import label_for_time_window


def calculate_enforcement_priority(
    prediction: HotspotPrediction,
    same_type_predicted_counts: list[float],
    planning_mode: str,
) -> dict[str, Any]:
    top_peak_probability = clamp(float(prediction.top_peak_window_probability or 0), 0, 1)
    components = {
        "pics_f_component": clamp(float(prediction.pics_f_score or 0) / 100, 0, 1),
        "predicted_pressure_component": percentile_rank(float(prediction.predicted_record_count or 0), same_type_predicted_counts),
        "confidence_component": clamp(float(prediction.confidence_score or 0) / 100, 0, 1),
        "peak_window_component": top_peak_probability,
        "hidden_visibility_component": 1.0 if prediction.hotspot_type == "hidden_grid" else 0.35,
        "baseline_risk_component": clamp(float(prediction.baseline_risk_score or 0) / 100, 0, 1),
        "evidence_actionability_component": _evidence_component(prediction),
        "station_priority_component": 0.5,
    }
    weights = MODE_WEIGHTS[planning_mode]
    score = 100 * (
        weights["pics_f"] * components["pics_f_component"]
        + weights["predicted_pressure"] * components["predicted_pressure_component"]
        + weights["confidence"] * components["confidence_component"]
        + weights["peak_window"] * components["peak_window_component"]
        + weights["hidden_visibility"] * components["hidden_visibility_component"]
        + weights["baseline_risk"] * components["baseline_risk_component"]
        + weights["evidence_actionability"] * components["evidence_actionability_component"]
        + weights["station_priority"] * components["station_priority_component"]
    )
    eps_score = round(clamp(score, 0, 100), 4)
    priority_level = priority_level_from_eps(eps_score)
    time_fields = _time_window_fields(prediction)
    action = _action_fields(prediction, time_fields["recommended_time_window_label"])
    reason_json = {
        "components": components,
        "weights": weights,
        "time_window_fallback": time_fields["time_window_fallback"],
        "why_selected": _reason_factors(prediction, eps_score, components),
    }
    reason_text = _reason_text(prediction, eps_score, time_fields["recommended_time_window_label"])
    recommendation_text = _recommendation_text(prediction, action["action_type"], time_fields["recommended_time_window_label"])
    return {
        "eps_score": eps_score,
        "priority_level": priority_level,
        "priority_label": priority_label_from_level(priority_level),
        "reason_json": reason_json,
        "reason_text": reason_text,
        "recommendation_text": recommendation_text,
        **time_fields,
        **action,
    }


def _evidence_component(prediction: HotspotPrediction) -> float:
    score_breakdown = prediction.score_breakdown or {}
    evidence = score_breakdown.get("evidence_component")
    if isinstance(evidence, int | float):
        return clamp(float(evidence), 0, 1)
    return clamp(float(prediction.confidence_score or 0) / 100, 0, 1)


def _time_window_fields(prediction: HotspotPrediction) -> dict[str, Any]:
    windows = prediction.predicted_peak_windows or []
    recommended_window = prediction.top_peak_window or "morning_peak"
    recommended_label = prediction.top_peak_window_label or label_for_time_window(recommended_window)
    secondary_window = None
    secondary_label = None
    if len(windows) > 1:
        secondary_window = windows[1].get("window")
        secondary_label = windows[1].get("label") or label_for_time_window(secondary_window)
    return {
        "recommended_time_window": recommended_window,
        "recommended_time_window_label": recommended_label,
        "secondary_time_window": secondary_window,
        "secondary_time_window_label": secondary_label,
        "time_window_fallback": prediction.top_peak_window is None,
    }


def _action_fields(prediction: HotspotPrediction, window_label: str) -> dict[str, str]:
    if float(prediction.confidence_score or 0) < 40:
        return {
            "action_type": "confidence_validation",
            "action_label": "Confidence Validation",
        }
    if prediction.hotspot_type == "hidden_grid":
        return {
            "action_type": "hidden_bottleneck_inspection",
            "action_label": "Hidden Bottleneck Inspection",
        }
    return {
        "action_type": "junction_peak_patrol",
        "action_label": "Junction Peak Patrol",
    }


def _reason_factors(prediction: HotspotPrediction, eps_score: float, components: dict[str, float]) -> list[str]:
    factors = [f"EPS {eps_score:.1f} from forecasted PICS-F {float(prediction.pics_f_score or 0):.1f}."]
    if prediction.hotspot_type == "hidden_grid":
        factors.append("Hidden bottleneck coverage is prioritized for non-junction visibility.")
    if components["peak_window_component"] > 0.5:
        factors.append("Peak-window probability is concentrated enough for time-windowed attention.")
    if float(prediction.confidence_score or 0) < 40:
        factors.append("Prediction confidence is limited; validate current conditions before heavy enforcement.")
    return factors


def _reason_text(prediction: HotspotPrediction, eps_score: float, window_label: str) -> str:
    station = prediction.police_station or "Unassigned Station"
    return (
        f"{prediction.display_name} is recommended for enforcement attention during {window_label} "
        f"because its EPS is {eps_score:.1f}, PICS-F is {float(prediction.pics_f_score or 0):.1f}, "
        f"and it belongs to {station}."
    )


def _recommendation_text(prediction: HotspotPrediction, action_type: str, window_label: str) -> str:
    if action_type == "confidence_validation":
        return f"Validate current conditions during {window_label} before assigning heavier enforcement attention."
    if prediction.hotspot_type == "hidden_grid":
        return (
            f"Inspect this non-junction segment during {window_label} because it shows predicted parking pressure "
            "and may not be visible through named junction monitoring."
        )
    return f"Deploy visible enforcement attention during {window_label} because this junction is forecasted as a priority parking pressure zone."
