from __future__ import annotations

import math
from statistics import median
from typing import Iterable


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, float(value)))


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    return float(numerator) / float(denominator) if denominator else default


def percentile_rank(value: float, values: Iterable[float]) -> float:
    ordered = sorted(float(item) for item in values)
    if not ordered:
        return 0.0
    if len(ordered) == 1:
        return 1.0
    lower_or_equal = sum(1 for item in ordered if item <= value)
    return clamp((lower_or_equal - 1) / (len(ordered) - 1), 0.0, 1.0)


def normalize_trend(value: float, minimum: float = 0.25, maximum: float = 3.0) -> float:
    return clamp(value, minimum, maximum)


def risk_level_from_pics_f(score: float) -> str:
    if score >= 81:
        return "critical"
    if score >= 61:
        return "high"
    if score >= 36:
        return "moderate"
    return "low"


def confidence_label_from_score(score: float) -> str:
    if score >= 71:
        return "high"
    if score >= 41:
        return "medium"
    return "low"


def mean(values: Iterable[float]) -> float:
    items = list(values)
    return sum(items) / len(items) if items else 0.0


def rmse(errors: Iterable[float]) -> float:
    items = list(errors)
    return math.sqrt(sum(error * error for error in items) / len(items)) if items else 0.0


def median_absolute(values: Iterable[float]) -> float:
    items = [abs(value) for value in values]
    return float(median(items)) if items else 0.0
