from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import ensure_database_available
from app.models.dataset import Dataset
from app.models.enforcement_plan_run import EnforcementPlanRun
from app.models.prediction_run import PredictionRun
from app.models.spatial_hotspot import SpatialHotspot
from app.schemas.reports import (
    ReportContextIds,
    ReportContextResponse,
    ReportDatasetOption,
    ReportPlanRunOption,
    ReportPredictionRunOption,
    ReportReadinessResponse,
)
from app.utils.enforcement_math import config_hash


DEFAULT_GLOBAL_PLAN_HASH_FOR_CURRENT_DATA = "4626f85c9770bcad391e633fc070b7107851fe2c2fd16bd7b4fe8f001f6111b7"


@dataclass(frozen=True)
class ResolvedReportContext:
    dataset: Dataset | None
    prediction_run: PredictionRun | None
    plan_run: EnforcementPlanRun | None
    selection_reason: str


def global_default_config_hash(prediction_run_id: UUID) -> str:
    return config_hash(
        {
            "prediction_run_id": prediction_run_id,
            "planning_mode": "balanced",
            "risk_levels": ["high", "critical"],
            "max_items": 50,
            "planning_units": 6,
            "max_items_per_unit": 8,
            "include_hidden_bottlenecks": True,
            "hidden_min_share": 0.30,
            "min_confidence_score": 0,
            "police_station": None,
            "time_windows": [],
            "allow_moderate_fallback": False,
        }
    )


def is_global_default_plan(run: EnforcementPlanRun) -> bool:
    return run.status == "completed" and run.config_hash == global_default_config_hash(run.prediction_run_id)


def is_balanced_plan(run: EnforcementPlanRun) -> bool:
    return run.planning_mode == "balanced"


def is_custom_plan(run: EnforcementPlanRun) -> bool:
    return not is_global_default_plan(run)


def resolve_report_context(
    db: Session,
    dataset_id: UUID | None = None,
    prediction_run_id: UUID | None = None,
    plan_run_id: UUID | None = None,
    raise_on_invalid_explicit: bool = True,
) -> ResolvedReportContext:
    ensure_database_available(db)
    if plan_run_id:
        plan = db.get(EnforcementPlanRun, plan_run_id)
        if plan is None:
            if raise_on_invalid_explicit:
                raise HTTPException(status_code=404, detail="Enforcement plan not found.")
            return ResolvedReportContext(None, None, None, "Requested enforcement plan was not found.")
        if plan.status != "completed":
            if raise_on_invalid_explicit:
                raise HTTPException(status_code=400, detail="Requested enforcement plan is not completed.")
            return ResolvedReportContext(None, None, None, "Requested enforcement plan is not completed.")
        prediction = db.get(PredictionRun, plan.prediction_run_id)
        dataset = db.get(Dataset, plan.dataset_id)
        return ResolvedReportContext(dataset, prediction, plan, "Explicit completed enforcement plan selected.")

    prediction = None
    if prediction_run_id:
        prediction = db.get(PredictionRun, prediction_run_id)
        if prediction is None:
            if raise_on_invalid_explicit:
                raise HTTPException(status_code=404, detail="Prediction run not found.")
            return ResolvedReportContext(None, None, None, "Requested prediction run was not found.")
        if prediction.status != "completed":
            if raise_on_invalid_explicit:
                raise HTTPException(status_code=400, detail="Requested prediction run is not completed.")
            return ResolvedReportContext(None, prediction, None, "Requested prediction run is not completed.")
    else:
        prediction_query = db.query(PredictionRun).filter(PredictionRun.status == "completed")
        if dataset_id:
            prediction_query = prediction_query.filter(PredictionRun.dataset_id == dataset_id)
        prediction = prediction_query.order_by(PredictionRun.completed_at.desc().nullslast(), PredictionRun.created_at.desc()).first()

    if prediction is None:
        dataset = db.get(Dataset, dataset_id) if dataset_id else _latest_dataset(db)
        return ResolvedReportContext(dataset, None, None, "No completed prediction run found.")

    dataset = db.get(Dataset, prediction.dataset_id)
    plan = _preferred_plan_for_prediction(db, prediction.id)
    if plan:
        if is_global_default_plan(plan):
            reason = "Latest completed global default balanced enforcement plan for the selected prediction run."
        elif is_balanced_plan(plan):
            reason = "No global default balanced plan found; latest completed balanced plan selected."
        else:
            reason = "No balanced plan found; latest completed enforcement plan selected."
    else:
        reason = "No completed enforcement plan found for the selected prediction run."
    return ResolvedReportContext(dataset, prediction, plan, reason)


def report_context_response(
    db: Session,
    dataset_id: UUID | None = None,
    prediction_run_id: UUID | None = None,
    plan_run_id: UUID | None = None,
) -> ReportContextResponse:
    resolved = resolve_report_context(db, dataset_id, prediction_run_id, plan_run_id)
    latest_prediction = _latest_completed_prediction(db)
    latest_dataset = _latest_dataset(db)
    selected_prediction = resolved.prediction_run or latest_prediction

    plan_rows = _plan_rows_for_prediction(db, selected_prediction.id) if selected_prediction else []
    global_plan = next((plan for plan in plan_rows if is_global_default_plan(plan)), None)
    balanced_plan = next((plan for plan in plan_rows if is_balanced_plan(plan)), None)
    latest_plan = plan_rows[0] if plan_rows else None

    selected_plan_id = resolved.plan_run.id if resolved.plan_run else None
    available_plan_options = [_plan_option(row, selected_plan_id) for row in plan_rows]
    available_plan_options.sort(
        key=lambda item: (
            not item.is_recommended_default,
            -float((item.completed_at or item.created_at).timestamp()),
            -float(item.created_at.timestamp()),
        )
    )
    return ReportContextResponse(
        recommended_default_context=ReportContextIds(
            dataset_id=resolved.dataset.id if resolved.dataset else None,
            prediction_run_id=resolved.prediction_run.id if resolved.prediction_run else None,
            plan_run_id=selected_plan_id,
            selection_reason=resolved.selection_reason,
        ),
        latest_dataset=_dataset_option(latest_dataset) if latest_dataset else None,
        latest_completed_prediction_run=_prediction_option(latest_prediction) if latest_prediction else None,
        latest_completed_global_default_plan=_plan_option(global_plan, selected_plan_id) if global_plan else None,
        latest_completed_balanced_plan=_plan_option(balanced_plan, selected_plan_id) if balanced_plan else None,
        latest_completed_plan=_plan_option(latest_plan, selected_plan_id) if latest_plan else None,
        available_prediction_runs=[_prediction_option(row) for row in _available_prediction_runs(db, resolved.dataset.id if resolved.dataset else dataset_id)],
        available_plan_runs=available_plan_options,
    )


def report_readiness_response(
    db: Session,
    dataset_id: UUID | None = None,
    prediction_run_id: UUID | None = None,
    plan_run_id: UUID | None = None,
) -> ReportReadinessResponse:
    try:
        resolved = resolve_report_context(
            db,
            dataset_id=dataset_id,
            prediction_run_id=prediction_run_id,
            plan_run_id=plan_run_id,
            raise_on_invalid_explicit=False,
        )
    except Exception:
        raise
    dataset = resolved.dataset
    prediction = resolved.prediction_run
    plan = resolved.plan_run
    spatial_ready = bool(dataset and _spatial_count(db, dataset.id) > 0)
    dataset_ready = dataset is not None
    prediction_ready = prediction is not None and prediction.status == "completed"
    plan_ready = plan is not None and plan.status == "completed"
    missing: list[str] = []
    if not dataset_ready:
        missing.append("No dataset available.")
    if dataset_ready and not spatial_ready:
        missing.append("No spatial intelligence found for the selected dataset.")
    if not prediction_ready:
        missing.append("No completed prediction run found for the selected context.")
    if prediction_ready and not plan_ready:
        missing.append("No completed enforcement plan found for the selected prediction run.")
    return ReportReadinessResponse(
        dataset_ready=dataset_ready,
        spatial_ready=spatial_ready,
        prediction_ready=prediction_ready,
        plan_ready=plan_ready,
        report_ready=dataset_ready and prediction_ready and plan_ready,
        missing_requirements=missing,
        recommended_context=ReportContextIds(
            dataset_id=dataset.id if dataset else None,
            prediction_run_id=prediction.id if prediction else None,
            plan_run_id=plan.id if plan else None,
            selection_reason=resolved.selection_reason,
        ),
    )


def _preferred_plan_for_prediction(db: Session, prediction_run_id: UUID) -> EnforcementPlanRun | None:
    rows = _plan_rows_for_prediction(db, prediction_run_id)
    return (
        next((plan for plan in rows if is_global_default_plan(plan)), None)
        or next((plan for plan in rows if is_balanced_plan(plan)), None)
        or (rows[0] if rows else None)
    )


def _plan_rows_for_prediction(db: Session, prediction_run_id: UUID) -> list[EnforcementPlanRun]:
    return (
        db.query(EnforcementPlanRun)
        .filter(EnforcementPlanRun.prediction_run_id == prediction_run_id, EnforcementPlanRun.status == "completed")
        .order_by(EnforcementPlanRun.completed_at.desc().nullslast(), EnforcementPlanRun.created_at.desc())
        .all()
    )


def _available_prediction_runs(db: Session, dataset_id: UUID | None) -> list[PredictionRun]:
    query = db.query(PredictionRun).filter(PredictionRun.status == "completed")
    if dataset_id:
        query = query.filter(PredictionRun.dataset_id == dataset_id)
    return query.order_by(PredictionRun.completed_at.desc().nullslast(), PredictionRun.created_at.desc()).limit(50).all()


def _latest_completed_prediction(db: Session) -> PredictionRun | None:
    return (
        db.query(PredictionRun)
        .filter(PredictionRun.status == "completed")
        .order_by(PredictionRun.completed_at.desc().nullslast(), PredictionRun.created_at.desc())
        .first()
    )


def _latest_dataset(db: Session) -> Dataset | None:
    return db.query(Dataset).order_by(Dataset.created_at.desc()).first()


def _spatial_count(db: Session, dataset_id: UUID) -> int:
    return int(db.query(func.count(SpatialHotspot.id)).filter(SpatialHotspot.dataset_id == dataset_id).scalar() or 0)


def _dataset_option(dataset: Dataset) -> ReportDatasetOption:
    return ReportDatasetOption(id=dataset.id, name=dataset.original_filename, status=dataset.status)


def _prediction_option(run: PredictionRun) -> ReportPredictionRunOption:
    return ReportPredictionRunOption(
        id=run.id,
        dataset_id=run.dataset_id,
        prediction_date=run.prediction_date,
        status=run.status,
        predictions_count=run.predictions_count,
        created_at=run.created_at,
        completed_at=run.completed_at,
    )


def _plan_option(run: EnforcementPlanRun, selected_plan_id: UUID | None) -> ReportPlanRunOption:
    global_default = is_global_default_plan(run)
    balanced = is_balanced_plan(run)
    reason = (
        "Global default balanced plan."
        if global_default
        else "Custom or filtered enforcement plan."
        if is_custom_plan(run)
        else "Balanced enforcement plan."
    )
    return ReportPlanRunOption(
        id=run.id,
        short_id=str(run.id)[:8],
        planning_mode=run.planning_mode,
        plan_date=run.plan_date,
        status=run.status,
        total_selected_items=run.total_selected_items,
        planning_units_created=run.planning_units_created,
        top_police_station=run.top_police_station,
        top_time_window_label=run.top_time_window_label,
        created_at=run.created_at,
        completed_at=run.completed_at,
        is_global_default_plan=global_default,
        is_balanced_plan=balanced,
        is_custom_plan=not global_default,
        is_recommended_default=global_default,
        selection_reason=reason if selected_plan_id != run.id else "Selected report plan. " + reason,
    )
