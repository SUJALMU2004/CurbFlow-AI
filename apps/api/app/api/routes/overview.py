from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.corridor_intelligence import CorridorIntelligence
from app.models.dataset import Dataset
from app.models.enforcement_plan_run import EnforcementPlanRun
from app.models.hotspot_prediction import HotspotPrediction
from app.models.processing_summary import DatasetProcessingSummary
from app.models.prediction_run import PredictionRun
from app.models.spatial_hotspot import SpatialHotspot
from app.services.dataset_service import get_dataset_count_safe
from app.services.mappls_service import MapplsService

router = APIRouter()


def _spatial_counts(db: Session) -> dict[str, int]:
    try:
        latest_dataset_id = (
            db.query(SpatialHotspot.dataset_id)
            .group_by(SpatialHotspot.dataset_id)
            .order_by(func.max(SpatialHotspot.updated_at).desc())
            .limit(1)
            .scalar()
        )
        if latest_dataset_id is None:
            return {
                "junction_hotspots": 0,
                "hidden_bottlenecks": 0,
                "corridors": 0,
                "critical_hotspots": 0,
                "high_hotspots": 0,
            }
        return {
            "junction_hotspots": int(
                db.query(func.count(SpatialHotspot.id))
                .filter(
                    SpatialHotspot.dataset_id == latest_dataset_id,
                    SpatialHotspot.hotspot_type == "junction",
                )
                .scalar()
                or 0
            ),
            "hidden_bottlenecks": int(
                db.query(func.count(SpatialHotspot.id))
                .filter(
                    SpatialHotspot.dataset_id == latest_dataset_id,
                    SpatialHotspot.hotspot_type == "hidden_grid",
                )
                .scalar()
                or 0
            ),
            "corridors": int(
                db.query(func.count(CorridorIntelligence.id))
                .filter(CorridorIntelligence.dataset_id == latest_dataset_id)
                .scalar()
                or 0
            ),
            "critical_hotspots": int(
                db.query(func.count(SpatialHotspot.id))
                .filter(
                    SpatialHotspot.dataset_id == latest_dataset_id,
                    SpatialHotspot.risk_level == "critical",
                )
                .scalar()
                or 0
            ),
            "high_hotspots": int(
                db.query(func.count(SpatialHotspot.id))
                .filter(
                    SpatialHotspot.dataset_id == latest_dataset_id,
                    SpatialHotspot.risk_level == "high",
                )
                .scalar()
                or 0
            ),
        }
    except Exception:
        return {
            "junction_hotspots": 0,
            "hidden_bottlenecks": 0,
            "corridors": 0,
            "critical_hotspots": 0,
            "high_hotspots": 0,
        }


def _prediction_summary(db: Session) -> dict[str, object]:
    try:
        run = (
            db.query(PredictionRun)
            .filter(PredictionRun.status == "completed")
            .order_by(PredictionRun.completed_at.desc().nullslast(), PredictionRun.created_at.desc())
            .first()
        )
        if run is None:
            return {
                "predictions_ready": False,
                "prediction_status": "Not Generated",
                "prediction_forecast_date": None,
                "predicted_high_risk_zones": 0,
                "predicted_critical_zones": 0,
                "top_predicted_zone": None,
                "average_prediction_confidence": 0,
            }
        top_prediction = (
            db.query(HotspotPrediction.display_name)
            .filter(HotspotPrediction.run_id == run.id)
            .order_by(HotspotPrediction.rank_overall.asc())
            .limit(1)
            .scalar()
        )
        return {
            "predictions_ready": True,
            "prediction_status": run.status,
            "prediction_forecast_date": run.prediction_date.isoformat(),
            "predicted_high_risk_zones": run.high_risk_count,
            "predicted_critical_zones": run.critical_risk_count,
            "top_predicted_zone": top_prediction,
            "average_prediction_confidence": run.avg_confidence_score,
        }
    except Exception:
        return {
            "predictions_ready": False,
            "prediction_status": "Unavailable",
            "prediction_forecast_date": None,
            "predicted_high_risk_zones": 0,
            "predicted_critical_zones": 0,
            "top_predicted_zone": None,
            "average_prediction_confidence": 0,
        }


def _enforcement_summary(db: Session) -> dict[str, object]:
    try:
        run = (
            db.query(EnforcementPlanRun)
            .filter(EnforcementPlanRun.status == "completed")
            .order_by(EnforcementPlanRun.completed_at.desc().nullslast(), EnforcementPlanRun.created_at.desc())
            .first()
        )
        if run is None:
            return {
                "enforcement_plan_ready": False,
                "enforcement_plan_status": "Not Generated",
                "enforcement_plan_date": None,
                "enforcement_recommended_zones": 0,
                "enforcement_planning_units": 0,
                "enforcement_top_police_station": None,
                "enforcement_top_time_window": None,
                "enforcement_average_eps": 0,
            }
        return {
            "enforcement_plan_ready": True,
            "enforcement_plan_status": run.status,
            "enforcement_plan_date": run.plan_date.isoformat(),
            "enforcement_recommended_zones": run.total_selected_items,
            "enforcement_planning_units": run.planning_units_created,
            "enforcement_top_police_station": run.top_police_station,
            "enforcement_top_time_window": run.top_time_window_label,
            "enforcement_average_eps": run.average_eps,
        }
    except Exception:
        return {
            "enforcement_plan_ready": False,
            "enforcement_plan_status": "Unavailable",
            "enforcement_plan_date": None,
            "enforcement_recommended_zones": 0,
            "enforcement_planning_units": 0,
            "enforcement_top_police_station": None,
            "enforcement_top_time_window": None,
            "enforcement_average_eps": 0,
        }


@router.get("/overview")
def get_overview(db: Session = Depends(get_db)) -> dict[str, object]:
    dataset_count = get_dataset_count_safe(db)
    spatial_counts = _spatial_counts(db)
    prediction_summary = _prediction_summary(db)
    enforcement_summary = _enforcement_summary(db)
    map_configured = MapplsService().static_key_available()
    try:
        latest_summary = (
            db.query(DatasetProcessingSummary, Dataset)
            .join(Dataset, DatasetProcessingSummary.dataset_id == Dataset.id)
            .order_by(DatasetProcessingSummary.updated_at.desc())
            .first()
        )
    except Exception:
        latest_summary = None
    if latest_summary:
        summary, dataset = latest_summary
        return {
            "total_records": summary.cleaned_rows,
            "datasets_uploaded": dataset_count,
            "critical_hotspots": spatial_counts["critical_hotspots"],
            "high_hotspots": spatial_counts["high_hotspots"],
            "junction_hotspots": spatial_counts["junction_hotspots"],
            "hidden_bottlenecks": spatial_counts["hidden_bottlenecks"],
            "corridors": spatial_counts["corridors"],
            **prediction_summary,
            **enforcement_summary,
            "map_provider": "mappls",
            "map_configured": map_configured,
            "dataset_status": dataset.status,
            "latest_dataset_status": dataset.status,
            "cleaned_records": summary.cleaned_rows,
            "named_junction_records": summary.named_junction_records,
            "no_junction_records": summary.no_junction_records,
            "average_evidence_confidence": summary.average_evidence_confidence,
        }

    try:
        latest_status = db.query(Dataset.status).order_by(Dataset.created_at.desc()).limit(1).scalar()
    except Exception:
        latest_status = None
    return {
            "total_records": 0,
            "datasets_uploaded": dataset_count,
            "critical_hotspots": spatial_counts["critical_hotspots"],
            "high_hotspots": spatial_counts["high_hotspots"],
            "junction_hotspots": spatial_counts["junction_hotspots"],
            "hidden_bottlenecks": spatial_counts["hidden_bottlenecks"],
            "corridors": spatial_counts["corridors"],
            **prediction_summary,
            **enforcement_summary,
            "map_provider": "mappls",
            "map_configured": map_configured,
            "dataset_status": latest_status or ("Uploaded" if dataset_count > 0 else "Not Uploaded"),
            "latest_dataset_status": latest_status or ("Uploaded" if dataset_count > 0 else "Not Uploaded"),
        "cleaned_records": 0,
        "named_junction_records": 0,
        "no_junction_records": 0,
        "average_evidence_confidence": 0,
    }
