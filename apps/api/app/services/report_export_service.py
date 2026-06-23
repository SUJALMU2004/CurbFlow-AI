from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.enforcement_plan_item import EnforcementPlanItem
from app.models.enforcement_plan_run import EnforcementPlanRun
from app.models.enforcement_plan_unit import EnforcementPlanUnit
from app.services.report_context_service import resolve_report_context
from app.utils.csv_export import rows_to_csv


PLAN_CSV_HEADERS = [
    "rank_overall",
    "unit_number",
    "unit_label",
    "rank_within_unit",
    "sequence_order",
    "display_name",
    "hotspot_type",
    "is_hidden_bottleneck",
    "police_station",
    "recommended_time_window",
    "recommended_time_window_label",
    "priority_level",
    "eps_score",
    "pics_f_score",
    "confidence_score",
    "predicted_record_count",
    "action_type",
    "action_label",
    "recommendation_text",
    "reason_text",
    "latitude",
    "longitude",
    "prediction_id",
    "spatial_hotspot_id",
    "plan_item_id",
]


def evaluation_json_filename(plan: EnforcementPlanRun | None, prediction_date: str | None) -> str:
    if plan:
        return f"curbflow-evaluation-report-{plan.plan_date.isoformat()}-{str(plan.id)[:8]}.json"
    return f"curbflow-evaluation-report-{prediction_date or 'partial'}.json"


def enforcement_plan_csv(db: Session, plan_run_id: UUID | None = None) -> tuple[str, str]:
    resolved = resolve_report_context(db, plan_run_id=plan_run_id)
    plan = resolved.plan_run
    if plan is None:
        raise HTTPException(status_code=404, detail="No completed enforcement plan is available for CSV export.")
    rows = (
        db.query(EnforcementPlanItem, EnforcementPlanUnit)
        .outerjoin(EnforcementPlanUnit, EnforcementPlanItem.plan_unit_id == EnforcementPlanUnit.id)
        .filter(EnforcementPlanItem.plan_run_id == plan.id)
        .order_by(EnforcementPlanItem.sequence_order.asc().nullslast(), EnforcementPlanItem.eps_score.desc())
        .all()
    )
    csv_rows = [_csv_row(item, unit) for item, unit in rows]
    filename = f"curbflow-enforcement-plan-{plan.plan_date.isoformat()}-{str(plan.id)[:8]}.csv"
    return filename, rows_to_csv(PLAN_CSV_HEADERS, csv_rows)


def _csv_row(item: EnforcementPlanItem, unit: EnforcementPlanUnit | None) -> dict[str, object]:
    return {
        "rank_overall": item.rank_overall,
        "unit_number": unit.unit_number if unit else None,
        "unit_label": unit.unit_label if unit else None,
        "rank_within_unit": item.rank_within_unit,
        "sequence_order": item.sequence_order,
        "display_name": item.display_name,
        "hotspot_type": item.hotspot_type,
        "is_hidden_bottleneck": item.hotspot_type == "hidden_grid",
        "police_station": item.police_station,
        "recommended_time_window": item.recommended_time_window,
        "recommended_time_window_label": item.recommended_time_window_label,
        "priority_level": item.priority_level,
        "eps_score": _round(item.eps_score),
        "pics_f_score": _round(item.pics_f_score),
        "confidence_score": _round(item.confidence_score),
        "predicted_record_count": _round(item.predicted_record_count),
        "action_type": item.action_type,
        "action_label": item.action_label,
        "recommendation_text": item.recommendation_text,
        "reason_text": item.reason_text,
        "latitude": item.latitude,
        "longitude": item.longitude,
        "prediction_id": str(item.prediction_id),
        "spatial_hotspot_id": str(item.spatial_hotspot_id),
        "plan_item_id": str(item.id),
    }


def _round(value: float | None) -> float | None:
    return round(float(value), 2) if value is not None else None
