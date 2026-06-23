from __future__ import annotations

from typing import Any

from app.models.spatial_hotspot import SpatialHotspot
from app.utils.prediction_math import safe_divide
from app.utils.time_window_labels import TIME_WINDOWS, label_for_time_window


def predict_peak_windows(feature: dict[str, Any], hotspot: SpatialHotspot) -> list[dict[str, Any]]:
    raw: dict[str, float] = {}
    all_time_shares = feature.get("all_time_window_shares") or {}
    for window in TIME_WINDOWS:
        raw[window] = (
            0.45 * float(feature.get(f"{window}_share_28d") or 0)
            + 0.35 * float(feature.get(f"{window}_share_7d") or 0)
            + 0.20 * float(all_time_shares.get(window) or 0)
        )
    if sum(raw.values()) <= 0:
        raw = _fallback_from_hotspot(hotspot)
    total = sum(raw.values())
    if total <= 0:
        raw = {"morning_peak": 1.0}
        total = 1.0
    ranked = sorted(raw.items(), key=lambda item: (-item[1], item[0]))[:2]
    return [
        {
            "window": window,
            "label": label_for_time_window(window),
            "probability": round(safe_divide(value, total), 4),
        }
        for window, value in ranked
    ]


def _fallback_from_hotspot(hotspot: SpatialHotspot) -> dict[str, float]:
    summary = hotspot.time_window_summary or {}
    values = {window: float(summary.get(window) or 0) for window in TIME_WINDOWS}
    return values
