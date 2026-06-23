from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.database import ensure_database_available
from app.models.corridor_intelligence import CorridorIntelligence
from app.models.spatial_hotspot import SpatialHotspot
from app.schemas.map_layers import GeoJsonResponse, HeatmapPoint, HeatmapResponse
from app.services.corridor_service import get_latest_corridor_dataset_id
from app.services.hotspot_service import get_latest_spatial_dataset_id
from app.utils.geojson_utils import feature_collection, point_feature, polygon_feature
from app.utils.spatial_grid import make_grid_polygon_coordinates

ALLOWED_RISK_LEVELS = {"low", "moderate", "high", "critical"}


def _selected_dataset_id(db: Session, dataset_id: UUID | None) -> UUID | None:
    return dataset_id or get_latest_spatial_dataset_id(db) or get_latest_corridor_dataset_id(db)


def _normalized_risk_levels(risk_levels: str | None = None, risk_level: str | None = None) -> list[str] | None:
    raw_values = risk_levels.split(",") if risk_levels else ([risk_level] if risk_level else [])
    normalized: list[str] = []
    for raw_value in raw_values:
        value = raw_value.strip().lower()
        if not value:
            continue
        if value not in ALLOWED_RISK_LEVELS:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid risk level '{raw_value}'. Allowed values: critical, high, low, moderate.",
            )
        if value not in normalized:
            normalized.append(value)
    return normalized or None


def _apply_risk_filter(query, column, risk_levels: str | None, risk_level: str | None):
    selected_levels = _normalized_risk_levels(risk_levels=risk_levels, risk_level=risk_level)
    if selected_levels:
        return query.filter(column.in_(selected_levels))
    return query


def _hotspot_properties(hotspot: SpatialHotspot) -> dict[str, object]:
    return {
        "id": str(hotspot.id),
        "name": hotspot.display_name,
        "type": hotspot.hotspot_type,
        "risk_level": hotspot.risk_level,
        "risk_score": hotspot.baseline_risk_score,
        "total_records": hotspot.total_records,
        "active_days": hotspot.active_days,
        "morning_peak_share": hotspot.morning_peak_share,
        "police_station": hotspot.police_station,
        "junction_name": hotspot.junction_name,
        "corridor_name": hotspot.corridor_name,
        "grid_id": hotspot.grid_id,
    }


def _corridor_properties(corridor: CorridorIntelligence) -> dict[str, object]:
    return {
        "id": str(corridor.id),
        "name": corridor.corridor_name,
        "risk_level": corridor.risk_level,
        "risk_score": corridor.corridor_risk_score,
        "total_records": corridor.total_records,
        "active_days": corridor.active_days,
        "morning_peak_share": corridor.morning_peak_share,
        "hidden_grid_count": corridor.hidden_grid_count,
        "junction_hotspot_count": corridor.junction_hotspot_count,
        "police_stations": corridor.police_stations or [],
    }


def hotspot_geojson(
    db: Session,
    dataset_id: UUID | None,
    risk_level: str | None = None,
    risk_levels: str | None = None,
    limit: int = 500,
) -> GeoJsonResponse:
    ensure_database_available(db)
    selected_dataset_id = _selected_dataset_id(db, dataset_id)
    if selected_dataset_id is None:
        return GeoJsonResponse(type="FeatureCollection", features=[])

    query = db.query(SpatialHotspot).filter(
        SpatialHotspot.dataset_id == selected_dataset_id,
        SpatialHotspot.hotspot_type == "junction",
    )
    query = _apply_risk_filter(query, SpatialHotspot.risk_level, risk_levels, risk_level)
    hotspots = query.order_by(SpatialHotspot.baseline_risk_score.desc()).limit(limit).all()
    collection = feature_collection(
        [
            point_feature(hotspot.id, hotspot.longitude, hotspot.latitude, _hotspot_properties(hotspot))
            for hotspot in hotspots
        ]
    )
    return GeoJsonResponse(**collection)


def hidden_bottleneck_geojson(
    db: Session,
    dataset_id: UUID | None,
    risk_level: str | None = None,
    risk_levels: str | None = None,
    limit: int = 500,
) -> GeoJsonResponse:
    ensure_database_available(db)
    selected_dataset_id = _selected_dataset_id(db, dataset_id)
    if selected_dataset_id is None:
        return GeoJsonResponse(type="FeatureCollection", features=[])

    query = db.query(SpatialHotspot).filter(
        SpatialHotspot.dataset_id == selected_dataset_id,
        SpatialHotspot.hotspot_type == "hidden_grid",
    )
    query = _apply_risk_filter(query, SpatialHotspot.risk_level, risk_levels, risk_level)
    hotspots = query.order_by(SpatialHotspot.baseline_risk_score.desc()).limit(limit).all()
    features = []
    for hotspot in hotspots:
        coordinates = None
        if hotspot.grid_id:
            try:
                grid_lat, grid_lon = [float(part) for part in hotspot.grid_id.split("_", 1)]
                coordinates = make_grid_polygon_coordinates(grid_lat, grid_lon)
            except ValueError:
                coordinates = None
        features.append(polygon_feature(hotspot.id, coordinates, _hotspot_properties(hotspot)))
    return GeoJsonResponse(**feature_collection(features))


def corridor_geojson(
    db: Session,
    dataset_id: UUID | None,
    risk_level: str | None = None,
    risk_levels: str | None = None,
    limit: int = 500,
) -> GeoJsonResponse:
    ensure_database_available(db)
    selected_dataset_id = _selected_dataset_id(db, dataset_id)
    if selected_dataset_id is None:
        return GeoJsonResponse(type="FeatureCollection", features=[])

    query = db.query(CorridorIntelligence).filter(CorridorIntelligence.dataset_id == selected_dataset_id)
    query = _apply_risk_filter(query, CorridorIntelligence.risk_level, risk_levels, risk_level)
    corridors = query.order_by(CorridorIntelligence.corridor_risk_score.desc()).limit(limit).all()
    collection = feature_collection(
        [
            point_feature(
                corridor.id,
                corridor.centroid_longitude,
                corridor.centroid_latitude,
                _corridor_properties(corridor),
            )
            for corridor in corridors
        ]
    )
    return GeoJsonResponse(**collection)


def heatmap_points(
    db: Session,
    dataset_id: UUID | None,
    risk_level: str | None = None,
    risk_levels: str | None = None,
    limit: int = 1000,
) -> HeatmapResponse:
    ensure_database_available(db)
    selected_dataset_id = _selected_dataset_id(db, dataset_id)
    if selected_dataset_id is None:
        return HeatmapResponse(points=[])

    query = db.query(SpatialHotspot).filter(
        SpatialHotspot.dataset_id == selected_dataset_id,
        SpatialHotspot.latitude.isnot(None),
        SpatialHotspot.longitude.isnot(None),
    )
    query = _apply_risk_filter(query, SpatialHotspot.risk_level, risk_levels, risk_level)
    hotspots = query.order_by(SpatialHotspot.baseline_risk_score.desc()).limit(limit).all()
    return HeatmapResponse(
        points=[
            HeatmapPoint(
                lat=float(hotspot.latitude),
                lng=float(hotspot.longitude),
                weight=round(float(hotspot.baseline_risk_score or 0) / 100, 4),
                risk_level=hotspot.risk_level,
                display_name=hotspot.display_name,
            )
            for hotspot in hotspots
            if hotspot.latitude is not None and hotspot.longitude is not None
        ]
    )
