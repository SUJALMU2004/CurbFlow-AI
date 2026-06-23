from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import ensure_database_available
from app.models.dataset import Dataset
from app.models.hotspot_prediction import HotspotPrediction
from app.models.prediction_run import PredictionRun
from app.services.prediction_service import latest_completed_run


@dataclass(frozen=True)
class EnforcementReadiness:
    dataset: Dataset
    prediction_run: PredictionRun
    prediction_rows_count: int


def check_enforcement_readiness(
    db: Session,
    dataset_id: UUID,
    prediction_run_id: UUID | None = None,
) -> EnforcementReadiness:
    ensure_database_available(db)
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    if prediction_run_id:
        prediction_run = db.get(PredictionRun, prediction_run_id)
        if prediction_run is None or prediction_run.status != "completed":
            raise HTTPException(status_code=400, detail="No completed prediction run found.")
        if prediction_run.dataset_id != dataset_id:
            raise HTTPException(status_code=400, detail="Prediction run does not belong to this dataset.")
    else:
        prediction_run = latest_completed_run(db, dataset_id=dataset_id)
        if prediction_run is None:
            raise HTTPException(status_code=400, detail="Prediction Intelligence must be generated before creating an Enforcement Plan.")

    prediction_rows_count = int(
        db.query(func.count(HotspotPrediction.id)).filter(HotspotPrediction.run_id == prediction_run.id).scalar() or 0
    )
    if prediction_rows_count == 0:
        raise HTTPException(status_code=400, detail="No eligible prediction rows found for planning.")

    return EnforcementReadiness(dataset=dataset, prediction_run=prediction_run, prediction_rows_count=prediction_rows_count)
