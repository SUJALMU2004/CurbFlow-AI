from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import Date, cast, func
from sqlalchemy.orm import Session

from app.database import ensure_database_available
from app.models.dataset import Dataset
from app.models.processing_summary import DatasetProcessingSummary
from app.models.spatial_hotspot import SpatialHotspot
from app.models.violation_cleaned import ViolationCleaned


@dataclass(frozen=True)
class PredictionReadiness:
    dataset: Dataset
    date_min: date
    date_max: date
    prediction_date: date
    spatial_hotspots_count: int
    eligible_hotspots_count: int


def check_prediction_readiness(
    db: Session,
    dataset_id: UUID,
    prediction_date: date | None = None,
) -> PredictionReadiness:
    ensure_database_available(db)
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    summary = db.query(DatasetProcessingSummary).filter(DatasetProcessingSummary.dataset_id == dataset_id).one_or_none()
    if summary is None:
        raise HTTPException(status_code=400, detail="Dataset must be processed before predictions can be generated.")

    feature_date_expr = func.coalesce(
        cast(func.timezone("UTC", ViolationCleaned.created_datetime_utc), Date),
        ViolationCleaned.created_date,
    )
    date_min, date_max, cleaned_count = (
        db.query(
            func.min(feature_date_expr),
            func.max(feature_date_expr),
            func.count(feature_date_expr),
        )
        .filter(ViolationCleaned.dataset_id == dataset_id, feature_date_expr.isnot(None))
        .one()
    )
    if not cleaned_count or date_min is None or date_max is None:
        raise HTTPException(status_code=400, detail="Dataset must be processed before predictions can be generated.")

    spatial_count = int(
        db.query(func.count(SpatialHotspot.id))
        .filter(
            SpatialHotspot.dataset_id == dataset_id,
            SpatialHotspot.hotspot_type.in_(["junction", "hidden_grid"]),
        )
        .scalar()
        or 0
    )
    if spatial_count == 0:
        raise HTTPException(status_code=400, detail="Spatial intelligence must be generated before predictions can be generated.")

    eligible_count = int(
        db.query(func.count(SpatialHotspot.id))
        .filter(
            SpatialHotspot.dataset_id == dataset_id,
            SpatialHotspot.hotspot_type.in_(["junction", "hidden_grid"]),
            (SpatialHotspot.active_days >= 3) | (SpatialHotspot.total_records >= 10),
        )
        .scalar()
        or 0
    )
    if eligible_count == 0:
        raise HTTPException(status_code=400, detail="No eligible spatial hotspots found for prediction.")

    return PredictionReadiness(
        dataset=dataset,
        date_min=date_min,
        date_max=date_max,
        prediction_date=prediction_date or date_max + timedelta(days=1),
        spatial_hotspots_count=spatial_count,
        eligible_hotspots_count=eligible_count,
    )
