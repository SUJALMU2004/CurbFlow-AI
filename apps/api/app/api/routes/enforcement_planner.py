from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.enforcement_planner import (
    EnforcementPlanDetailResponse,
    EnforcementPlanItemListResponse,
    EnforcementPlanRunListResponse,
    EnforcementPlanSummaryResponse,
    EnforcementPlanUnitResponse,
    GenerateEnforcementPlanRequest,
    GenerateEnforcementPlanResponse,
)
from app.services import enforcement_planner_service

router = APIRouter()


@router.post("/datasets/{dataset_id}/generate-enforcement-plan", response_model=GenerateEnforcementPlanResponse)
def generate_enforcement_plan(
    dataset_id: UUID,
    payload: GenerateEnforcementPlanRequest | None = None,
    db: Session = Depends(get_db),
) -> GenerateEnforcementPlanResponse:
    return enforcement_planner_service.generate_enforcement_plan(db, dataset_id, payload or GenerateEnforcementPlanRequest())


@router.get("/enforcement-plans", response_model=EnforcementPlanRunListResponse)
def list_enforcement_plans(
    dataset_id: UUID | None = None,
    prediction_run_id: UUID | None = None,
    status: str | None = None,
    planning_mode: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> EnforcementPlanRunListResponse:
    return enforcement_planner_service.list_enforcement_plans(
        db,
        dataset_id=dataset_id,
        prediction_run_id=prediction_run_id,
        status=status,
        planning_mode=planning_mode,
        limit=limit,
        offset=offset,
    )


@router.get("/enforcement-plans/{plan_run_id}", response_model=EnforcementPlanDetailResponse)
def get_enforcement_plan(plan_run_id: UUID, db: Session = Depends(get_db)) -> EnforcementPlanDetailResponse:
    return enforcement_planner_service.get_enforcement_plan_detail(db, plan_run_id)


@router.get("/enforcement-plans/{plan_run_id}/items", response_model=EnforcementPlanItemListResponse)
def get_enforcement_plan_items(
    plan_run_id: UUID,
    priority_level: str | None = None,
    hotspot_type: str | None = None,
    police_station: str | None = None,
    time_window: str | None = None,
    unit_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> EnforcementPlanItemListResponse:
    return enforcement_planner_service.list_enforcement_plan_items(
        db,
        plan_run_id,
        priority_level=priority_level,
        hotspot_type=hotspot_type,
        police_station=police_station,
        time_window=time_window,
        unit_id=unit_id,
        limit=limit,
        offset=offset,
    )


@router.get("/enforcement-plans/{plan_run_id}/units", response_model=list[EnforcementPlanUnitResponse])
def get_enforcement_plan_units(plan_run_id: UUID, db: Session = Depends(get_db)) -> list[EnforcementPlanUnitResponse]:
    return enforcement_planner_service.list_enforcement_plan_units(db, plan_run_id)


@router.get("/enforcement-plans/{plan_run_id}/summary", response_model=EnforcementPlanSummaryResponse)
def get_enforcement_plan_summary(plan_run_id: UUID, db: Session = Depends(get_db)) -> EnforcementPlanSummaryResponse:
    return enforcement_planner_service.enforcement_plan_summary(db, plan_run_id=plan_run_id)
