from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.schemas.hotspot import HotspotDetailResponse, HotspotListResponse
from app.services.hotspot_service import get_hotspot_detail, list_hotspots


def list_hidden_bottlenecks(
    db: Session,
    dataset_id: UUID | None,
    risk_level: str | None = None,
    police_station: str | None = None,
    limit: int = 50,
    offset: int = 0,
    sort_by: str = "baseline_risk_score",
    sort_order: str = "desc",
) -> HotspotListResponse:
    return list_hotspots(
        db=db,
        dataset_id=dataset_id,
        hotspot_type="hidden_grid",
        risk_level=risk_level,
        police_station=police_station,
        limit=limit,
        offset=offset,
        sort_by=sort_by,
        sort_order=sort_order,
    )


def get_hidden_bottleneck_detail(db: Session, hotspot_id: UUID) -> HotspotDetailResponse:
    return get_hotspot_detail(db=db, hotspot_id=hotspot_id)
