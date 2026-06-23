from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.models.enforcement_plan_item import EnforcementPlanItem
from app.models.enforcement_plan_unit import EnforcementPlanUnit
from app.services.enforcement_planner_service import latest_completed_plan
from app.utils.enforcement_math import validate_priority_levels
from app.utils.geojson_utils import feature_collection, point_feature


def enforcement_plan_geojson(
    db: Session,
    plan_run_id: UUID | None = None,
    dataset_id: UUID | None = None,
    priority_levels: str | None = None,
    time_window: str | None = None,
    police_station: str | None = None,
    limit: int = 100,
) -> dict:
    run = latest_completed_plan(db, plan_run_id=plan_run_id, dataset_id=dataset_id)
    if run is None:
        return {"type": "FeatureCollection", "features": []}

    selected_priorities = validate_priority_levels(priority_levels.split(",")) if priority_levels else None
    query = (
        db.query(EnforcementPlanItem, EnforcementPlanUnit)
        .outerjoin(EnforcementPlanUnit, EnforcementPlanItem.plan_unit_id == EnforcementPlanUnit.id)
        .filter(
            EnforcementPlanItem.plan_run_id == run.id,
            EnforcementPlanItem.latitude.isnot(None),
            EnforcementPlanItem.longitude.isnot(None),
        )
    )
    if selected_priorities:
        query = query.filter(EnforcementPlanItem.priority_level.in_(selected_priorities))
    if time_window:
        query = query.filter(EnforcementPlanItem.recommended_time_window == time_window)
    if police_station:
        query = query.filter(EnforcementPlanItem.police_station == police_station)
    rows = (
        query.order_by(EnforcementPlanItem.sequence_order.asc().nullslast(), EnforcementPlanItem.eps_score.desc())
        .limit(limit)
        .all()
    )
    return feature_collection(
        [
            point_feature(
                item.id,
                item.longitude,
                item.latitude,
                {
                    "plan_item_id": str(item.id),
                    "plan_run_id": str(item.plan_run_id),
                    "plan_unit_id": str(item.plan_unit_id) if item.plan_unit_id else None,
                    "unit_label": unit.unit_label if unit else None,
                    "unit_number": unit.unit_number if unit else None,
                    "sequence_order": item.sequence_order,
                    "rank_within_unit": item.rank_within_unit,
                    "display_name": item.display_name,
                    "name": item.display_name,
                    "hotspot_type": item.hotspot_type,
                    "type": item.hotspot_type,
                    "priority_level": item.priority_level,
                    "priority_label": item.priority_label,
                    "risk_level": item.priority_level,
                    "eps_score": item.eps_score,
                    "risk_score": item.eps_score,
                    "pics_f_score": item.pics_f_score,
                    "predicted_record_count": item.predicted_record_count,
                    "confidence_score": item.confidence_score,
                    "police_station": item.police_station,
                    "recommended_time_window": item.recommended_time_window,
                    "recommended_time_window_label": item.recommended_time_window_label,
                    "action_type": item.action_type,
                    "action_label": item.action_label,
                    "recommendation_text": item.recommendation_text,
                },
            )
            for item, unit in rows
        ]
    )
