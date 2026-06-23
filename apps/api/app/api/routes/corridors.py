from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.corridor import CorridorDetailResponse, CorridorListResponse
from app.services import corridor_service

router = APIRouter()


@router.get("", response_model=CorridorListResponse)
def list_corridors(
    dataset_id: UUID | None = None,
    risk_level: str | None = None,
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    sort_by: str = Query(default="corridor_risk_score"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_db),
) -> CorridorListResponse:
    return corridor_service.list_corridors(
        db=db,
        dataset_id=dataset_id,
        risk_level=risk_level,
        limit=limit,
        offset=offset,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/{corridor_id}", response_model=CorridorDetailResponse)
def get_corridor(corridor_id: UUID, db: Session = Depends(get_db)) -> CorridorDetailResponse:
    return corridor_service.get_corridor_detail(db=db, corridor_id=corridor_id)
