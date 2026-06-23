from typing import Any

from pydantic import BaseModel


class MapConfigResponse(BaseModel):
    provider: str
    configured: bool
    sdkVersion: str
    layer: str
    staticKeyAvailable: bool
    message: str


class GeoJsonResponse(BaseModel):
    type: str
    features: list[dict[str, Any]]


class HeatmapPoint(BaseModel):
    lat: float
    lng: float
    weight: float
    risk_level: str
    display_name: str


class HeatmapResponse(BaseModel):
    points: list[HeatmapPoint]
