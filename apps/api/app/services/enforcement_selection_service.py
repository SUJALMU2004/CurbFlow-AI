from __future__ import annotations

import math
from collections import defaultdict
from typing import Any

from app.models.hotspot_prediction import HotspotPrediction
from app.services.enforcement_priority_service import calculate_enforcement_priority


def effective_hidden_min_share(planning_mode: str, requested_share: float, include_hidden: bool) -> float:
    if not include_hidden:
        return 0.0
    if planning_mode == "risk_first":
        return 0.0
    if planning_mode == "hidden_bottleneck_first":
        return max(requested_share, 0.50)
    if planning_mode == "high_confidence_first" and requested_share == 0.30:
        return 0.20
    return requested_share


def build_ranked_candidates(
    predictions: list[HotspotPrediction],
    planning_mode: str,
) -> list[dict[str, Any]]:
    counts_by_type: dict[str, list[float]] = defaultdict(list)
    for prediction in predictions:
        counts_by_type[prediction.hotspot_type].append(float(prediction.predicted_record_count or 0))

    candidates = []
    for prediction in predictions:
        priority = calculate_enforcement_priority(prediction, counts_by_type[prediction.hotspot_type], planning_mode)
        candidates.append({"prediction": prediction, **priority})

    candidates.sort(key=_candidate_sort_key)
    return candidates


def select_plan_candidates(
    candidates: list[dict[str, Any]],
    effective_max_items: int,
    hidden_min_share: float,
    include_hidden_bottlenecks: bool,
    cap_hidden_to_target: bool = False,
) -> list[dict[str, Any]]:
    if not candidates or effective_max_items <= 0:
        return []

    available = [
        candidate
        for candidate in candidates
        if include_hidden_bottlenecks or candidate["prediction"].hotspot_type != "hidden_grid"
    ]
    hidden_candidates = [candidate for candidate in available if candidate["prediction"].hotspot_type == "hidden_grid"]
    non_hidden_candidates = [candidate for candidate in available if candidate["prediction"].hotspot_type != "hidden_grid"]
    hidden_target = min(len(hidden_candidates), math.ceil(effective_max_items * hidden_min_share))
    selected = hidden_candidates[:hidden_target]
    selected_ids = {candidate["prediction"].id for candidate in selected}

    fill_pool = non_hidden_candidates if cap_hidden_to_target else available
    for candidate in fill_pool:
        if len(selected) >= effective_max_items:
            break
        if candidate["prediction"].id in selected_ids:
            continue
        selected.append(candidate)
        selected_ids.add(candidate["prediction"].id)

    if len(selected) < effective_max_items:
        for candidate in available:
            if len(selected) >= effective_max_items:
                break
            if candidate["prediction"].id in selected_ids:
                continue
            selected.append(candidate)
            selected_ids.add(candidate["prediction"].id)

    selected.sort(key=_candidate_sort_key)
    for index, candidate in enumerate(selected, start=1):
        candidate["rank_overall"] = index
    return selected


def _candidate_sort_key(candidate: dict[str, Any]) -> tuple[float, float, float, str, str]:
    prediction = candidate["prediction"]
    return (
        -float(candidate["eps_score"]),
        -float(prediction.pics_f_score or 0),
        -float(prediction.predicted_record_count or 0),
        -float(prediction.confidence_score or 0),
        str(prediction.display_name),
    )
