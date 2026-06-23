from __future__ import annotations

import hashlib
import json
from typing import Any

from fastapi import HTTPException

from app.utils.prediction_math import clamp, percentile_rank, safe_divide

ALLOWED_RISK_LEVELS = {"low", "moderate", "high", "critical"}
ALLOWED_PRIORITY_LEVELS = {"monitor", "priority_watch", "high_priority", "urgent_priority"}
ALLOWED_PLANNING_MODES = {"balanced", "risk_first", "hidden_bottleneck_first", "high_confidence_first"}
ALLOWED_TIME_WINDOWS = {"late_night", "early_morning", "morning_peak", "afternoon", "evening", "night"}

PRIORITY_LABELS = {
    "monitor": "Monitor",
    "priority_watch": "Priority Watch",
    "high_priority": "High Priority",
    "urgent_priority": "Urgent Priority",
}

MODE_WEIGHTS = {
    "balanced": {
        "pics_f": 0.35,
        "predicted_pressure": 0.18,
        "confidence": 0.14,
        "peak_window": 0.12,
        "hidden_visibility": 0.08,
        "baseline_risk": 0.06,
        "evidence_actionability": 0.04,
        "station_priority": 0.03,
    },
    "risk_first": {
        "pics_f": 0.42,
        "predicted_pressure": 0.24,
        "confidence": 0.10,
        "peak_window": 0.10,
        "hidden_visibility": 0.04,
        "baseline_risk": 0.06,
        "evidence_actionability": 0.03,
        "station_priority": 0.01,
    },
    "hidden_bottleneck_first": {
        "pics_f": 0.30,
        "predicted_pressure": 0.15,
        "confidence": 0.12,
        "peak_window": 0.10,
        "hidden_visibility": 0.20,
        "baseline_risk": 0.06,
        "evidence_actionability": 0.04,
        "station_priority": 0.03,
    },
    "high_confidence_first": {
        "pics_f": 0.28,
        "predicted_pressure": 0.14,
        "confidence": 0.25,
        "peak_window": 0.10,
        "hidden_visibility": 0.06,
        "baseline_risk": 0.06,
        "evidence_actionability": 0.08,
        "station_priority": 0.03,
    },
}


def normalize_planning_mode(value: str) -> str:
    normalized = value.strip().lower()
    if normalized not in ALLOWED_PLANNING_MODES:
        raise HTTPException(status_code=400, detail=f"Invalid planning mode '{value}'.")
    return normalized


def validate_risk_levels(values: list[str]) -> list[str]:
    normalized: list[str] = []
    for raw_value in values:
        value = raw_value.strip().lower()
        if value not in ALLOWED_RISK_LEVELS:
            raise HTTPException(status_code=400, detail=f"Invalid risk level '{raw_value}'.")
        if value not in normalized:
            normalized.append(value)
    if not normalized:
        raise HTTPException(status_code=400, detail="At least one risk level is required.")
    return normalized


def validate_priority_levels(values: list[str] | None) -> list[str] | None:
    if not values:
        return None
    normalized: list[str] = []
    for raw_value in values:
        value = raw_value.strip().lower()
        if value not in ALLOWED_PRIORITY_LEVELS:
            raise HTTPException(status_code=400, detail=f"Invalid priority level '{raw_value}'.")
        if value not in normalized:
            normalized.append(value)
    return normalized or None


def validate_time_windows(values: list[str] | None) -> list[str]:
    normalized: list[str] = []
    for raw_value in values or []:
        value = raw_value.strip().lower()
        if value not in ALLOWED_TIME_WINDOWS:
            raise HTTPException(status_code=400, detail=f"Invalid time window '{raw_value}'.")
        if value not in normalized:
            normalized.append(value)
    return normalized


def priority_level_from_eps(score: float) -> str:
    if score >= 81:
        return "urgent_priority"
    if score >= 66:
        return "high_priority"
    if score >= 41:
        return "priority_watch"
    return "monitor"


def priority_label_from_level(level: str) -> str:
    return PRIORITY_LABELS.get(level, "Monitor")


def canonical_planner_config(config: dict[str, Any]) -> dict[str, Any]:
    canonical = {
        "prediction_run_id": str(config.get("prediction_run_id")),
        "planning_mode": normalize_planning_mode(str(config.get("planning_mode", "balanced"))),
        "risk_levels": sorted(validate_risk_levels(list(config.get("risk_levels") or ["high", "critical"]))),
        "max_items": int(config.get("max_items", 50)),
        "planning_units": int(config.get("planning_units", 6)),
        "max_items_per_unit": int(config.get("max_items_per_unit", 8)),
        "include_hidden_bottlenecks": bool(config.get("include_hidden_bottlenecks", True)),
        "hidden_min_share": round(float(config.get("hidden_min_share", 0.30)), 4),
        "min_confidence_score": round(float(config.get("min_confidence_score", 0)), 4),
        "police_station": (str(config.get("police_station")).strip() if config.get("police_station") else None),
        "time_windows": sorted(validate_time_windows(list(config.get("time_windows") or []))),
        "allow_moderate_fallback": bool(config.get("allow_moderate_fallback", False)),
    }
    return canonical


def config_hash(config: dict[str, Any]) -> str:
    payload = json.dumps(canonical_planner_config(config), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


__all__ = [
    "MODE_WEIGHTS",
    "clamp",
    "config_hash",
    "canonical_planner_config",
    "percentile_rank",
    "priority_label_from_level",
    "priority_level_from_eps",
    "safe_divide",
    "validate_priority_levels",
    "validate_risk_levels",
    "validate_time_windows",
]
