from __future__ import annotations

from typing import Any
import uuid
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from app.database import ensure_database_available
from app.models.enforcement_plan_item import EnforcementPlanItem
from app.models.enforcement_plan_run import EnforcementPlanRun
from app.models.enforcement_plan_unit import EnforcementPlanUnit
from app.models.hotspot_prediction import HotspotPrediction
from app.schemas.enforcement_planner import (
    EnforcementPlanDetailResponse,
    EnforcementPlanItemListResponse,
    EnforcementPlanItemResponse,
    EnforcementPlanRunListResponse,
    EnforcementPlanRunResponse,
    EnforcementPlanSummaryResponse,
    EnforcementPlanUnitResponse,
    GenerateEnforcementPlanRequest,
    GenerateEnforcementPlanResponse,
)
from app.services.enforcement_assignment_service import create_planning_units
from app.services.enforcement_readiness_service import check_enforcement_readiness
from app.services.enforcement_selection_service import (
    build_ranked_candidates,
    effective_hidden_min_share,
    select_plan_candidates,
)
from app.services.enforcement_summary_service import summarize_plan
from app.utils.enforcement_math import (
    canonical_planner_config,
    config_hash,
    normalize_planning_mode,
    validate_priority_levels,
)

PLANNER_NAME = "operational_enforcement_planner"
PLANNER_VERSION = "v1"


def generate_enforcement_plan(
    db: Session,
    dataset_id: UUID,
    request: GenerateEnforcementPlanRequest,
) -> GenerateEnforcementPlanResponse:
    readiness = check_enforcement_readiness(db, dataset_id, request.prediction_run_id)
    prediction_run = readiness.prediction_run
    effective_max_items = min(request.max_items, request.planning_units * request.max_items_per_unit)
    canonical_config = canonical_planner_config(
        {
            **request.model_dump(exclude={"force"}),
            "prediction_run_id": prediction_run.id,
        }
    )
    canonical_config["effective_max_items"] = effective_max_items
    hash_value = config_hash(canonical_config)
    _mark_stale_running_runs(db, dataset_id, prediction_run.id, hash_value)

    existing = _existing_completed_plan(db, dataset_id, prediction_run.id, prediction_run.prediction_date, request.planning_mode, hash_value)
    if existing and not request.force:
        return _generate_response(existing, "Existing completed enforcement plan reused.")
    if request.force:
        _delete_previous_outputs(db, dataset_id, prediction_run.id, prediction_run.prediction_date, request.planning_mode, hash_value)

    run = EnforcementPlanRun(
        dataset_id=dataset_id,
        prediction_run_id=prediction_run.id,
        planner_name=PLANNER_NAME,
        planner_version=PLANNER_VERSION,
        plan_date=prediction_run.prediction_date,
        planning_mode=request.planning_mode,
        config_hash=hash_value,
        status="running",
        message="Enforcement plan generation started.",
        config_json=canonical_config,
        max_items=request.max_items,
        effective_max_items=effective_max_items,
        planning_units_requested=request.planning_units,
        max_items_per_unit=request.max_items_per_unit,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    try:
        predictions = _load_candidate_predictions(db, prediction_run.id, request)
        if not predictions and request.allow_moderate_fallback and "moderate" not in request.risk_levels:
            predictions = _load_candidate_predictions(db, prediction_run.id, request, override_risk_levels=["moderate"])
        candidates = build_ranked_candidates(predictions, request.planning_mode)
        hidden_share = effective_hidden_min_share(request.planning_mode, request.hidden_min_share, request.include_hidden_bottlenecks)
        selected = select_plan_candidates(
            candidates,
            effective_max_items,
            hidden_share,
            request.include_hidden_bottlenecks,
            cap_hidden_to_target=request.planning_mode in {"balanced", "high_confidence_first"},
        )
        units, final_items = create_planning_units(selected, request.planning_units, request.max_items_per_unit)
        _insert_units_and_items(db, run, units, final_items)
        summary = summarize_plan(final_items, units)
        _apply_summary(run, summary)
        run.status = "completed"
        run.message = "Enforcement priority plan generated successfully"
        run.completed_at = func.now()
        db.commit()
        db.refresh(run)
        return _generate_response(run, "Enforcement priority plan generated successfully")
    except Exception as exc:
        db.rollback()
        failed_run = db.get(EnforcementPlanRun, run.id)
        if failed_run:
            failed_run.status = "failed"
            failed_run.error_message = str(exc)
            failed_run.completed_at = func.now()
            db.commit()
        raise


def latest_completed_plan(db: Session, plan_run_id: UUID | None = None, dataset_id: UUID | None = None) -> EnforcementPlanRun | None:
    ensure_database_available(db)
    if plan_run_id:
        return db.query(EnforcementPlanRun).filter(EnforcementPlanRun.id == plan_run_id, EnforcementPlanRun.status == "completed").one_or_none()
    query = db.query(EnforcementPlanRun).filter(EnforcementPlanRun.status == "completed")
    if dataset_id:
        query = query.filter(EnforcementPlanRun.dataset_id == dataset_id)
    return query.order_by(EnforcementPlanRun.completed_at.desc().nullslast(), EnforcementPlanRun.created_at.desc()).first()


def list_enforcement_plans(
    db: Session,
    dataset_id: UUID | None = None,
    prediction_run_id: UUID | None = None,
    status: str | None = None,
    planning_mode: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> EnforcementPlanRunListResponse:
    selected_planning_mode = normalize_planning_mode(planning_mode) if planning_mode else None
    ensure_database_available(db)
    query = db.query(EnforcementPlanRun)
    if dataset_id:
        query = query.filter(EnforcementPlanRun.dataset_id == dataset_id)
    if prediction_run_id:
        query = query.filter(EnforcementPlanRun.prediction_run_id == prediction_run_id)
    if status:
        query = query.filter(EnforcementPlanRun.status == status)
    if selected_planning_mode:
        query = query.filter(EnforcementPlanRun.planning_mode == selected_planning_mode)
    total = query.count()
    rows = query.order_by(EnforcementPlanRun.created_at.desc()).offset(offset).limit(limit).all()
    return EnforcementPlanRunListResponse(
        items=[EnforcementPlanRunResponse.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


def get_enforcement_plan_detail(db: Session, plan_run_id: UUID) -> EnforcementPlanDetailResponse:
    run = (
        db.query(EnforcementPlanRun)
        .options(selectinload(EnforcementPlanRun.units), selectinload(EnforcementPlanRun.items))
        .filter(EnforcementPlanRun.id == plan_run_id)
        .one_or_none()
    )
    if run is None:
        raise HTTPException(status_code=404, detail="Enforcement plan not found.")
    units = sorted(run.units, key=lambda unit: unit.unit_number)
    top_items = sorted(run.items, key=lambda item: item.sequence_order or 999999)[:50]
    return EnforcementPlanDetailResponse(
        run=EnforcementPlanRunResponse.model_validate(run),
        units=[EnforcementPlanUnitResponse.model_validate(unit) for unit in units],
        top_items=[EnforcementPlanItemResponse.model_validate(item) for item in top_items],
    )


def list_enforcement_plan_items(
    db: Session,
    plan_run_id: UUID,
    priority_level: str | None = None,
    hotspot_type: str | None = None,
    police_station: str | None = None,
    time_window: str | None = None,
    unit_id: UUID | None = None,
    limit: int = 50,
    offset: int = 0,
) -> EnforcementPlanItemListResponse:
    query = db.query(EnforcementPlanItem).filter(EnforcementPlanItem.plan_run_id == plan_run_id)
    if priority_level:
        validate_priority_levels([priority_level])
        query = query.filter(EnforcementPlanItem.priority_level == priority_level)
    if hotspot_type:
        query = query.filter(EnforcementPlanItem.hotspot_type == hotspot_type)
    if police_station:
        query = query.filter(EnforcementPlanItem.police_station == police_station)
    if time_window:
        query = query.filter(EnforcementPlanItem.recommended_time_window == time_window)
    if unit_id:
        query = query.filter(EnforcementPlanItem.plan_unit_id == unit_id)
    total = query.count()
    rows = query.order_by(EnforcementPlanItem.sequence_order.asc().nullslast(), EnforcementPlanItem.eps_score.desc()).offset(offset).limit(limit).all()
    return EnforcementPlanItemListResponse(
        items=[EnforcementPlanItemResponse.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


def list_enforcement_plan_units(db: Session, plan_run_id: UUID) -> list[EnforcementPlanUnitResponse]:
    rows = db.query(EnforcementPlanUnit).filter(EnforcementPlanUnit.plan_run_id == plan_run_id).order_by(EnforcementPlanUnit.unit_number.asc()).all()
    return [EnforcementPlanUnitResponse.model_validate(row) for row in rows]


def enforcement_plan_summary(db: Session, plan_run_id: UUID | None = None, dataset_id: UUID | None = None) -> EnforcementPlanSummaryResponse:
    run = latest_completed_plan(db, plan_run_id=plan_run_id, dataset_id=dataset_id)
    if run is None:
        return EnforcementPlanSummaryResponse()
    summary = run.summary_json or {}
    return EnforcementPlanSummaryResponse(
        run=EnforcementPlanRunResponse.model_validate(run),
        priority_summary=summary.get("priority_summary") or {},
        station_summary=summary.get("station_summary") or {},
        time_window_summary=summary.get("time_window_summary") or {},
        hotspot_type_summary=summary.get("hotspot_type_summary") or {},
        predicted_records_covered=run.predicted_records_covered,
        average_eps=run.average_eps,
        average_confidence=run.average_confidence,
    )


def _load_candidate_predictions(
    db: Session,
    prediction_run_id: UUID,
    request: GenerateEnforcementPlanRequest,
    override_risk_levels: list[str] | None = None,
) -> list[HotspotPrediction]:
    risk_levels = override_risk_levels or list(request.risk_levels)
    query = db.query(HotspotPrediction).filter(
        HotspotPrediction.run_id == prediction_run_id,
        HotspotPrediction.predicted_risk_level.in_(risk_levels),
        HotspotPrediction.confidence_score >= request.min_confidence_score,
    )
    if request.police_station:
        query = query.filter(HotspotPrediction.police_station == request.police_station)
    if request.time_windows:
        query = query.filter(HotspotPrediction.top_peak_window.in_(list(request.time_windows)))
    if not request.include_hidden_bottlenecks:
        query = query.filter(HotspotPrediction.hotspot_type != "hidden_grid")
    return query.order_by(HotspotPrediction.rank_overall.asc().nullslast(), HotspotPrediction.id.asc()).all()


def _insert_units_and_items(
    db: Session,
    run: EnforcementPlanRun,
    units: list[dict[str, Any]],
    final_items: list[dict[str, Any]],
) -> None:
    unit_rows = [
        {
            "id": unit["id"],
            "plan_run_id": run.id,
            "dataset_id": run.dataset_id,
            "prediction_run_id": run.prediction_run_id,
            "unit_number": unit["unit_number"],
            "unit_label": unit["unit_label"],
            "police_station": unit["police_station"],
            "recommended_time_window": unit["recommended_time_window"],
            "recommended_time_window_label": unit["recommended_time_window_label"],
            "item_count": unit["item_count"],
            "predicted_records_covered": unit["predicted_records_covered"],
            "total_eps": unit["total_eps"],
            "average_eps": unit["average_eps"],
            "average_pics_f": unit["average_pics_f"],
            "average_confidence": unit["average_confidence"],
            "top_zone_names": unit["top_zone_names"],
        }
        for unit in units
    ]
    if unit_rows:
        db.bulk_insert_mappings(EnforcementPlanUnit, unit_rows)
    item_rows = []
    for item in final_items:
        prediction = item["prediction"]
        item_rows.append(
            {
                "id": uuid.uuid4(),
                "plan_run_id": run.id,
                "plan_unit_id": item.get("plan_unit_id"),
                "dataset_id": run.dataset_id,
                "prediction_run_id": run.prediction_run_id,
                "prediction_id": prediction.id,
                "spatial_hotspot_id": prediction.spatial_hotspot_id,
                "plan_date": run.plan_date,
                "hotspot_type": prediction.hotspot_type,
                "display_name": prediction.display_name,
                "police_station": item.get("police_station") or prediction.police_station or "Unassigned Station",
                "latitude": prediction.latitude,
                "longitude": prediction.longitude,
                "eps_score": item["eps_score"],
                "priority_level": item["priority_level"],
                "priority_label": item["priority_label"],
                "pics_f_score": prediction.pics_f_score,
                "predicted_record_count": prediction.predicted_record_count,
                "confidence_score": prediction.confidence_score,
                "baseline_risk_score": prediction.baseline_risk_score,
                "recommended_time_window": item["recommended_time_window"],
                "recommended_time_window_label": item["recommended_time_window_label"],
                "secondary_time_window": item["secondary_time_window"],
                "secondary_time_window_label": item["secondary_time_window_label"],
                "action_type": item["action_type"],
                "action_label": item["action_label"],
                "reason_json": item["reason_json"],
                "reason_text": item["reason_text"],
                "recommendation_text": item["recommendation_text"],
                "rank_overall": item.get("rank_overall"),
                "rank_within_unit": item.get("rank_within_unit"),
                "sequence_order": item.get("sequence_order"),
            }
        )
    if item_rows:
        db.bulk_insert_mappings(EnforcementPlanItem, item_rows)


def _apply_summary(run: EnforcementPlanRun, summary: dict[str, Any]) -> None:
    for key, value in summary.items():
        if hasattr(run, key):
            setattr(run, key, value)


def _existing_completed_plan(
    db: Session,
    dataset_id: UUID,
    prediction_run_id: UUID,
    plan_date,
    planning_mode: str,
    hash_value: str,
) -> EnforcementPlanRun | None:
    return (
        db.query(EnforcementPlanRun)
        .filter(
            EnforcementPlanRun.dataset_id == dataset_id,
            EnforcementPlanRun.prediction_run_id == prediction_run_id,
            EnforcementPlanRun.plan_date == plan_date,
            EnforcementPlanRun.planner_name == PLANNER_NAME,
            EnforcementPlanRun.planner_version == PLANNER_VERSION,
            EnforcementPlanRun.planning_mode == planning_mode,
            EnforcementPlanRun.config_hash == hash_value,
            EnforcementPlanRun.status == "completed",
        )
        .order_by(EnforcementPlanRun.completed_at.desc().nullslast(), EnforcementPlanRun.created_at.desc())
        .first()
    )


def _delete_previous_outputs(
    db: Session,
    dataset_id: UUID,
    prediction_run_id: UUID,
    plan_date,
    planning_mode: str,
    hash_value: str,
) -> None:
    previous_runs = (
        db.query(EnforcementPlanRun)
        .filter(
            EnforcementPlanRun.dataset_id == dataset_id,
            EnforcementPlanRun.prediction_run_id == prediction_run_id,
            EnforcementPlanRun.plan_date == plan_date,
            EnforcementPlanRun.planner_name == PLANNER_NAME,
            EnforcementPlanRun.planner_version == PLANNER_VERSION,
            EnforcementPlanRun.planning_mode == planning_mode,
            EnforcementPlanRun.config_hash == hash_value,
        )
        .all()
    )
    previous_run_ids = [run.id for run in previous_runs]
    if previous_run_ids:
        db.query(EnforcementPlanItem).filter(EnforcementPlanItem.plan_run_id.in_(previous_run_ids)).delete(synchronize_session=False)
        db.query(EnforcementPlanUnit).filter(EnforcementPlanUnit.plan_run_id.in_(previous_run_ids)).delete(synchronize_session=False)
        db.query(EnforcementPlanRun).filter(EnforcementPlanRun.id.in_(previous_run_ids)).delete(synchronize_session=False)
        db.commit()


def _mark_stale_running_runs(db: Session, dataset_id: UUID, prediction_run_id: UUID, hash_value: str) -> None:
    stale_runs = (
        db.query(EnforcementPlanRun)
        .filter(
            EnforcementPlanRun.dataset_id == dataset_id,
            EnforcementPlanRun.prediction_run_id == prediction_run_id,
            EnforcementPlanRun.config_hash == hash_value,
            EnforcementPlanRun.status == "running",
        )
        .all()
    )
    for run in stale_runs:
        run.status = "failed"
        run.error_message = "Enforcement plan generation was interrupted before completion."
        run.completed_at = func.now()
    if stale_runs:
        db.commit()


def _generate_response(run: EnforcementPlanRun, message: str) -> GenerateEnforcementPlanResponse:
    return GenerateEnforcementPlanResponse(
        plan_run_id=run.id,
        dataset_id=run.dataset_id,
        prediction_run_id=run.prediction_run_id,
        status=run.status,
        plan_date=run.plan_date,
        planning_mode=run.planning_mode,
        config_hash=run.config_hash,
        effective_max_items=run.effective_max_items,
        planning_units_created=run.planning_units_created,
        total_selected_items=run.total_selected_items,
        junction_items=run.junction_items,
        hidden_grid_items=run.hidden_grid_items,
        urgent_priority_items=run.urgent_priority_items,
        high_priority_items=run.high_priority_items,
        priority_watch_items=run.priority_watch_items,
        monitor_items=run.monitor_items,
        predicted_records_covered=run.predicted_records_covered,
        average_eps=run.average_eps,
        average_pics_f=run.average_pics_f,
        average_confidence=run.average_confidence,
        top_police_station=run.top_police_station,
        top_time_window_label=run.top_time_window_label,
        message=message,
    )
