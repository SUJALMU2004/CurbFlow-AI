from __future__ import annotations

from typing import Any


def point_feature(feature_id: Any, longitude: float | None, latitude: float | None, properties: dict[str, Any]) -> dict | None:
    if latitude is None or longitude is None:
        return None
    return {
        "type": "Feature",
        "id": str(feature_id),
        "geometry": {
            "type": "Point",
            "coordinates": [float(longitude), float(latitude)],
        },
        "properties": properties,
    }


def polygon_feature(feature_id: Any, coordinates: list[list[float]] | None, properties: dict[str, Any]) -> dict | None:
    if not coordinates or len(coordinates) < 4:
        return None
    return {
        "type": "Feature",
        "id": str(feature_id),
        "geometry": {
            "type": "Polygon",
            "coordinates": [coordinates],
        },
        "properties": properties,
    }


def feature_collection(features: list[dict | None]) -> dict:
    return {
        "type": "FeatureCollection",
        "features": [feature for feature in features if feature is not None],
    }
