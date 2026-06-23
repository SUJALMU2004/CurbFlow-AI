from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.map_layers import GeoJsonResponse, HeatmapResponse, MapConfigResponse
from app.schemas.maps import MapProviderStatusResponse, MapTokenResponse
from app.services import map_layer_service
from app.services import enforcement_map_layer_service
from app.services import prediction_map_layer_service
from app.services.mappls_service import MapplsService

router = APIRouter()


@router.get("/provider", response_model=MapProviderStatusResponse)
def get_map_provider() -> MapProviderStatusResponse:
    return MapplsService().provider_status()


@router.get("/token", response_model=MapTokenResponse)
def get_map_token() -> MapTokenResponse:
    return MapplsService().deprecated_token_response()


@router.get("/config", response_model=MapConfigResponse)
def get_map_config() -> MapConfigResponse:
    return MapplsService().map_config()


@router.get("/hotspots.geojson", response_model=GeoJsonResponse)
def get_hotspot_geojson(
    dataset_id: UUID | None = None,
    risk_level: str | None = None,
    risk_levels: str | None = None,
    limit: int = Query(default=500, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> GeoJsonResponse:
    return map_layer_service.hotspot_geojson(
        db=db,
        dataset_id=dataset_id,
        risk_level=risk_level,
        risk_levels=risk_levels,
        limit=limit,
    )


@router.get("/hidden-bottlenecks.geojson", response_model=GeoJsonResponse)
def get_hidden_bottleneck_geojson(
    dataset_id: UUID | None = None,
    risk_level: str | None = None,
    risk_levels: str | None = None,
    limit: int = Query(default=500, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> GeoJsonResponse:
    return map_layer_service.hidden_bottleneck_geojson(
        db=db,
        dataset_id=dataset_id,
        risk_level=risk_level,
        risk_levels=risk_levels,
        limit=limit,
    )


@router.get("/heatmap", response_model=HeatmapResponse)
def get_heatmap(
    dataset_id: UUID | None = None,
    risk_level: str | None = None,
    risk_levels: str | None = None,
    limit: int = Query(default=1000, ge=1, le=2000),
    db: Session = Depends(get_db),
) -> HeatmapResponse:
    return map_layer_service.heatmap_points(
        db=db,
        dataset_id=dataset_id,
        risk_level=risk_level,
        risk_levels=risk_levels,
        limit=limit,
    )


@router.get("/corridors.geojson", response_model=GeoJsonResponse)
def get_corridor_geojson(
    dataset_id: UUID | None = None,
    risk_level: str | None = None,
    risk_levels: str | None = None,
    limit: int = Query(default=500, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> GeoJsonResponse:
    return map_layer_service.corridor_geojson(
        db=db,
        dataset_id=dataset_id,
        risk_level=risk_level,
        risk_levels=risk_levels,
        limit=limit,
    )


@router.get("/predictions.geojson", response_model=GeoJsonResponse)
def get_prediction_geojson(
    run_id: UUID | None = None,
    dataset_id: UUID | None = None,
    risk_level: str | None = None,
    risk_levels: str | None = "high,critical",
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> GeoJsonResponse:
    return GeoJsonResponse(
        **prediction_map_layer_service.prediction_geojson(
            db=db,
            run_id=run_id,
            dataset_id=dataset_id,
            risk_level=risk_level,
            risk_levels=risk_levels,
            limit=limit,
        )
    )


@router.get("/enforcement-plan.geojson", response_model=GeoJsonResponse)
def get_enforcement_plan_geojson(
    plan_run_id: UUID | None = None,
    dataset_id: UUID | None = None,
    risk_levels: str | None = None,
    priority_levels: str | None = None,
    time_window: str | None = None,
    police_station: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> GeoJsonResponse:
    if risk_levels is not None:
        raise HTTPException(status_code=400, detail="Enforcement plan layer uses priority_levels, not risk_levels.")
    return GeoJsonResponse(
        **enforcement_map_layer_service.enforcement_plan_geojson(
            db=db,
            plan_run_id=plan_run_id,
            dataset_id=dataset_id,
            priority_levels=priority_levels,
            time_window=time_window,
            police_station=police_station,
            limit=limit,
        )
    )
