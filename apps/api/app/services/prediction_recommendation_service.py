from __future__ import annotations

from app.models.spatial_hotspot import SpatialHotspot


def build_recommendation(hotspot: SpatialHotspot, risk_level: str, peak_label: str | None) -> str:
    priority = {
        "low": "Monitor",
        "moderate": "Priority Watch",
        "high": "High Enforcement Priority",
        "critical": "Critical Enforcement Priority",
    }.get(risk_level, "Monitor")
    window = peak_label or "the predicted peak window"
    if hotspot.hotspot_type == "hidden_grid":
        return f"{priority} - inspect this hidden road segment during {window} because it shows predicted parking pressure."
    return f"{priority} - deploy enforcement during {window} due to recurring predicted parking pressure."
