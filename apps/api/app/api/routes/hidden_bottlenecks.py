from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.hotspot import HotspotDetailResponse, HotspotListResponse
from app.services import hidden_bottleneck_service

router = APIRouter()


@router.get("", response_model=HotspotListResponse)
def list_hidden_bottlenecks(
    dataset_id: UUID | None = None,
    risk_level: str | None = None,
    police_station: str | None = None,
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    sort_by: str = Query(default="baseline_risk_score"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_db),
) -> HotspotListResponse:
    return hidden_bottleneck_service.list_hidden_bottlenecks(
        db=db,
        dataset_id=dataset_id,
        risk_level=risk_level,
        police_station=police_station,
        limit=limit,
        offset=offset,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/{hotspot_id}", response_model=HotspotDetailResponse)
def get_hidden_bottleneck(hotspot_id: UUID, db: Session = Depends(get_db)) -> HotspotDetailResponse:
    return hidden_bottleneck_service.get_hidden_bottleneck_detail(db=db, hotspot_id=hotspot_id)
