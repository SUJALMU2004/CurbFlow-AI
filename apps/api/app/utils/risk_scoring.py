from __future__ import annotations

from typing import Any


def _clamp(value: Any, minimum: float = 0.0, maximum: float = 1.0) -> float:
    try:
        number = float(value or 0)
    except (TypeError, ValueError):
        number = 0.0
    return max(minimum, min(maximum, number))


def calculate_percentile_scores(items: list[dict], value_key: str) -> dict[str, float]:
    if not items:
        return {}
    ordered = sorted(items, key=lambda item: float(item.get(value_key) or 0))
    if len(ordered) == 1:
        return {str(ordered[0]["hotspot_key"]): 1.0}

    scores: dict[str, float] = {}
    denominator = len(ordered) - 1
    for index, item in enumerate(ordered):
        scores[str(item["hotspot_key"])] = round(index / denominator, 6)
    return scores


def risk_level_from_score(score: float) -> str:
    if score <= 30:
        return "low"
    if score <= 55:
        return "moderate"
    if score <= 75:
        return "high"
    return "critical"


def calculate_baseline_score(metrics: dict, hotspot_type: str, total_dataset_days: int) -> tuple[float, dict]:
    total_records = float(metrics.get("total_records") or 0)
    total_days = max(1, int(total_dataset_days or 1))
    components = {
        "volume_score": _clamp(metrics.get("volume_score")),
        "persistence_score": _clamp((metrics.get("active_days") or 0) / total_days),
        "severity_score": _clamp((metrics.get("avg_violation_severity") or 0) / 2.8),
        "obstruction_score": _clamp((metrics.get("avg_vehicle_obstruction") or 0) / 4.5),
        "morning_peak_score": _clamp((metrics.get("morning_peak_records") or 0) / total_records if total_records else 0),
        "multi_violation_score": _clamp((metrics.get("multi_violation_records") or 0) / total_records if total_records else 0),
        "repeat_vehicle_score": _clamp((metrics.get("repeat_vehicle_count") or 0) / total_records if total_records else 0),
        "evidence_confidence_score": _clamp(metrics.get("avg_evidence_confidence")),
    }
    weights = {
        "volume_score": 0.25,
        "persistence_score": 0.18,
        "severity_score": 0.15,
        "obstruction_score": 0.12,
        "morning_peak_score": 0.10,
        "multi_violation_score": 0.08,
        "repeat_vehicle_score": 0.07,
        "evidence_confidence_score": 0.05,
    }
    weighted_total = sum(components[name] * weights[name] for name in weights)
    score = weighted_total * 100
    hidden_bonus = 5.0 if hotspot_type == "hidden_grid" else 0.0
    score = min(100.0, score + hidden_bonus)
    breakdown = {
        **{name: round(value, 4) for name, value in components.items()},
        "hidden_grid_bonus": hidden_bonus,
        "weighted_total": round(weighted_total, 4),
    }
    return round(score, 2), breakdown
