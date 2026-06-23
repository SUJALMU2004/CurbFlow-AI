from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import ensure_database_available
from app.models.corridor_intelligence import CorridorIntelligence
from app.models.dataset import Dataset
from app.models.processing_summary import DatasetProcessingSummary
from app.models.spatial_hotspot import SpatialHotspot
from app.schemas.spatial import SpatialGenerationResponse
from app.services.corridor_service import generate_corridors, update_corridor_geometry
from app.services.hotspot_service import (
    generate_hidden_grid_hotspots,
    generate_junction_hotspots,
    update_spatial_hotspot_geometry,
)


def _total_dataset_days(summary: DatasetProcessingSummary) -> int:
    start = summary.date_min_ist or summary.date_min_utc
    end = summary.date_max_ist or summary.date_max_utc
    if isinstance(start, datetime) and isinstance(end, datetime):
        return max(1, (end.date() - start.date()).days + 1)
    return 1


def _clean_spatial_hotspot_row(row: dict[str, Any]) -> dict[str, Any]:
    allowed = {
        column.name
        for column in SpatialHotspot.__table__.columns
        if column.name not in {"id", "created_at", "updated_at"}
    }
    return {key: value for key, value in row.items() if key in allowed}


def _clean_corridor_row(row: dict[str, Any]) -> dict[str, Any]:
    allowed = {
        column.name
        for column in CorridorIntelligence.__table__.columns
        if column.name not in {"id", "created_at", "updated_at"}
    }
    return {key: value for key, value in row.items() if key in allowed}


def generate_spatial_intelligence(db: Session, dataset_id: UUID) -> SpatialGenerationResponse:
    ensure_database_available(db)
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    summary = db.query(DatasetProcessingSummary).filter(DatasetProcessingSummary.dataset_id == dataset_id).one_or_none()
    if summary is None or not summary.cleaned_rows:
        raise HTTPException(
            status_code=400,
            detail="Dataset must be processed through Phase 2 before spatial intelligence can be generated.",
        )

    total_days = _total_dataset_days(summary)
    try:
        db.query(CorridorIntelligence).filter(CorridorIntelligence.dataset_id == dataset_id).delete(
            synchronize_session=False
        )
        db.query(SpatialHotspot).filter(SpatialHotspot.dataset_id == dataset_id).delete(synchronize_session=False)
        db.flush()

        junction_rows = generate_junction_hotspots(db, dataset_id, total_days)
        hidden_rows = generate_hidden_grid_hotspots(db, dataset_id, total_days)
        hotspot_rows = [
            _clean_spatial_hotspot_row({**row, "dataset_id": dataset_id})
            for row in [*junction_rows, *hidden_rows]
        ]
        if hotspot_rows:
            db.add_all(SpatialHotspot(**row) for row in hotspot_rows)
            db.flush()
            update_spatial_hotspot_geometry(db, dataset_id)

        corridor_rows = [
            _clean_corridor_row({**row, "dataset_id": dataset_id})
            for row in generate_corridors(db, dataset_id, total_days)
        ]
        if corridor_rows:
            db.add_all(CorridorIntelligence(**row) for row in corridor_rows)
            db.flush()
            update_corridor_geometry(db, dataset_id)

        dataset.status = "spatial_ready"
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Spatial intelligence generation failed: {exc}") from exc

    critical_hotspots = int(
        db.query(func.count(SpatialHotspot.id))
        .filter(SpatialHotspot.dataset_id == dataset_id, SpatialHotspot.risk_level == "critical")
        .scalar()
        or 0
    )
    high_hotspots = int(
        db.query(func.count(SpatialHotspot.id))
        .filter(SpatialHotspot.dataset_id == dataset_id, SpatialHotspot.risk_level == "high")
        .scalar()
        or 0
    )

    return SpatialGenerationResponse(
        dataset_id=dataset_id,
        status="completed",
        junction_hotspots=len(junction_rows),
        hidden_bottlenecks=len(hidden_rows),
        corridors=len(corridor_rows),
        critical_hotspots=critical_hotspots,
        high_hotspots=high_hotspots,
        message="Spatial intelligence generated from Phase 2 cleaned records.",
    )
