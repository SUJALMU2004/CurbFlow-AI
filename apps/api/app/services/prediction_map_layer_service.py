from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.models.hotspot_prediction import HotspotPrediction
from app.services.map_layer_service import _normalized_risk_levels
from app.services.prediction_service import latest_completed_run
from app.utils.geojson_utils import feature_collection, point_feature


def prediction_geojson(
    db: Session,
    run_id: UUID | None = None,
    dataset_id: UUID | None = None,
    risk_level: str | None = None,
    risk_levels: str | None = "high,critical",
    limit: int = 100,
) -> dict:
    run = latest_completed_run(db, run_id=run_id, dataset_id=dataset_id)
    if run is None:
        return {"type": "FeatureCollection", "features": []}
    selected_levels = _normalized_risk_levels(risk_levels=risk_levels, risk_level=risk_level)
    query = db.query(HotspotPrediction).filter(HotspotPrediction.run_id == run.id)
    if selected_levels:
        query = query.filter(HotspotPrediction.predicted_risk_level.in_(selected_levels))
    rows = (
        query.filter(HotspotPrediction.latitude.isnot(None), HotspotPrediction.longitude.isnot(None))
        .order_by(HotspotPrediction.rank_overall.asc(), HotspotPrediction.id.asc())
        .limit(limit)
        .all()
    )
    return feature_collection(
        [
            point_feature(
                row.id,
                row.longitude,
                row.latitude,
                {
                    "id": str(row.id),
                    "run_id": str(row.run_id),
                    "name": row.display_name,
                    "type": row.hotspot_type,
                    "risk_level": row.predicted_risk_level,
                    "pics_f_score": row.pics_f_score,
                    "predicted_record_count": row.predicted_record_count,
                    "confidence_score": row.confidence_score,
                    "confidence_label": row.confidence_label,
                    "top_peak_window_label": row.top_peak_window_label,
                    "recommendation_text": row.recommendation_text,
                    "rank_overall": row.rank_overall,
                    "police_station": row.police_station,
                },
            )
            for row in rows
        ]
    )
