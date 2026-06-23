from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.predictions import (
    GeneratePredictionsRequest,
    GeneratePredictionsResponse,
    PredictionDetailResponse,
    PredictionListResponse,
    PredictionRunListResponse,
    PredictionRunResponse,
    PredictionSummaryResponse,
)
from app.services import prediction_service

router = APIRouter()


@router.post("/datasets/{dataset_id}/generate-predictions", response_model=GeneratePredictionsResponse)
def generate_predictions(
    dataset_id: UUID,
    payload: GeneratePredictionsRequest | None = None,
    db: Session = Depends(get_db),
) -> GeneratePredictionsResponse:
    return prediction_service.generate_predictions(db, dataset_id, payload or GeneratePredictionsRequest())


@router.get("/prediction-runs", response_model=PredictionRunListResponse)
def list_prediction_runs(
    dataset_id: UUID | None = None,
    status: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> PredictionRunListResponse:
    return prediction_service.list_prediction_runs(db, dataset_id=dataset_id, status=status, limit=limit, offset=offset)


@router.get("/prediction-runs/{run_id}", response_model=PredictionRunResponse)
def get_prediction_run(run_id: UUID, db: Session = Depends(get_db)) -> PredictionRunResponse:
    return prediction_service.get_prediction_run(db, run_id)


@router.get("/predictions/summary", response_model=PredictionSummaryResponse)
def get_prediction_summary(
    run_id: UUID | None = None,
    dataset_id: UUID | None = None,
    db: Session = Depends(get_db),
) -> PredictionSummaryResponse:
    return prediction_service.prediction_summary(db, run_id=run_id, dataset_id=dataset_id)


@router.get("/predictions", response_model=PredictionListResponse)
def list_predictions(
    dataset_id: UUID | None = None,
    run_id: UUID | None = None,
    hotspot_type: str | None = None,
    risk_level: str | None = None,
    risk_levels: str | None = None,
    confidence_label: str | None = None,
    police_station: str | None = None,
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    sort_by: str = Query(default="rank_overall", pattern="^(pics_f_score|predicted_record_count|confidence_score|rank_overall)$"),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_db),
) -> PredictionListResponse:
    return prediction_service.list_predictions(
        db,
        run_id=run_id,
        dataset_id=dataset_id,
        hotspot_type=hotspot_type,
        risk_level=risk_level,
        risk_levels=risk_levels,
        confidence_label=confidence_label,
        police_station=police_station,
        limit=limit,
        offset=offset,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/predictions/{prediction_id}", response_model=PredictionDetailResponse)
def get_prediction_detail(prediction_id: UUID, db: Session = Depends(get_db)) -> PredictionDetailResponse:
    return prediction_service.get_prediction_detail(db, prediction_id)
