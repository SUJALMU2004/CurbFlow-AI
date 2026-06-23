from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.database import ensure_database_available
from app.models.corridor_intelligence import CorridorIntelligence
from app.models.spatial_hotspot import SpatialHotspot
from app.schemas.corridor import CorridorDetailResponse, CorridorListItem, CorridorListResponse
from app.services.spatial_aggregation import (
    fetch_count_summary,
    fetch_repeat_vehicle_counts,
    fetch_top_vehicle_types,
    fetch_top_violation_types,
)
from app.utils.corridor_extractor import KNOWN_CORRIDOR_KEYS, display_corridor_name
from app.utils.risk_scoring import calculate_baseline_score, calculate_percentile_scores, risk_level_from_score


def _round(value: Any) -> float:
    return round(float(value or 0), 4)


def _share(part: int, total: int) -> float:
    return round(part / total, 4) if total else 0.0


def _records_per_day(total: int, active_days: int) -> float:
    return round(total / active_days, 2) if active_days else 0.0


def _sql_literal(value: str) -> str:
    return value.replace("'", "''")


def _corridor_case_sql() -> str:
    known_cases = "\n".join(
        f"WHEN normalized.location_key LIKE '%{_sql_literal(key)}%' THEN '{_sql_literal(key)}'"
        for key in KNOWN_CORRIDOR_KEYS
    )
    return f"""
        CASE
            {known_cases}
            WHEN normalized.location_key ~ '(road|rd|street|circle|underpass|flyover|market|layout)' THEN left(normalized.location_key, 120)
            ELSE 'unknown_corridor'
        END
    """


def corridor_base_sql() -> str:
    return f"""
        SELECT
            cleaned.id AS cleaned_record_id,
            {_corridor_case_sql()} AS group_key,
            cleaned.*
        FROM violation_records_cleaned cleaned
        CROSS JOIN LATERAL (
            SELECT trim(
                both '_' from regexp_replace(
                    lower(coalesce(cleaned.normalized_location_text, cleaned.location_text, '')),
                    '[^a-z0-9]+',
                    '_',
                    'g'
                )
            ) AS location_key
        ) normalized
        WHERE cleaned.dataset_id = CAST(:dataset_id AS uuid)
          AND cleaned.latitude BETWEEN 8 AND 38
          AND cleaned.longitude BETWEEN 68 AND 98
    """


def corridor_filtered_base_sql() -> str:
    return f"""
        SELECT *
        FROM ({corridor_base_sql()}) corridor_base
        WHERE group_key <> 'unknown_corridor'
    """


def _police_stations(value: Any) -> list[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [str(item) for item in value if item]
    return [str(value)]


def _display_name(corridor_key: str) -> str:
    return display_corridor_name(corridor_key[:120])


def _base_metrics(row: dict[str, Any]) -> dict[str, Any]:
    total_records = int(row["total_records"] or 0)
    active_days = int(row["active_days"] or 0)
    morning_peak_records = int(row["morning_peak_records"] or 0)
    weekend_records = int(row["weekend_records"] or 0)
    multi_violation_records = int(row.get("multi_violation_records") or 0)
    repeat_vehicle_count = int(row.get("repeat_vehicle_count") or 0)
    return {
        "total_records": total_records,
        "active_days": active_days,
        "records_per_active_day": _records_per_day(total_records, active_days),
        "hidden_grid_count": int(row.get("hidden_grid_count") or 0),
        "junction_hotspot_count": int(row.get("junction_hotspot_count") or 0),
        "avg_vehicle_obstruction": _round(row["avg_vehicle_obstruction"]),
        "avg_violation_severity": _round(row["avg_violation_severity"]),
        "avg_evidence_confidence": _round(row["avg_evidence_confidence"]),
        "morning_peak_records": morning_peak_records,
        "morning_peak_share": _share(morning_peak_records, total_records),
        "weekend_records": weekend_records,
        "weekend_share": _share(weekend_records, total_records),
        "multi_violation_records": multi_violation_records,
        "repeat_vehicle_count": repeat_vehicle_count,
        "centroid_latitude": _round(row["centroid_latitude"]) if row["centroid_latitude"] is not None else None,
        "centroid_longitude": _round(row["centroid_longitude"]) if row["centroid_longitude"] is not None else None,
    }


def _hydrate_corridor_summaries(db: Session, dataset_id: UUID, base_sql: str, rows: list[dict[str, Any]]) -> None:
    top_vehicles = fetch_top_vehicle_types(db, dataset_id, base_sql)
    top_violations = fetch_top_violation_types(db, dataset_id, base_sql)
    time_summary = fetch_count_summary(db, dataset_id, base_sql, "time_window")
    repeat_counts = fetch_repeat_vehicle_counts(db, dataset_id, base_sql)
    hidden_counts = {
        str(name): int(count)
        for name, count in (
            db.query(SpatialHotspot.corridor_name, func.count(SpatialHotspot.id))
            .filter(
                SpatialHotspot.dataset_id == dataset_id,
                SpatialHotspot.hotspot_type == "hidden_grid",
                SpatialHotspot.corridor_name.isnot(None),
            )
            .group_by(SpatialHotspot.corridor_name)
            .all()
        )
    }

    for row in rows:
        key = row["corridor_key"]
        row["corridor_name"] = _display_name(key)
        row["police_stations"] = _police_stations(row.get("police_stations"))
        row["top_vehicle_types"] = top_vehicles.get(key, [])
        row["top_violation_types"] = top_violations.get(key, [])
        row["time_window_summary"] = time_summary.get(key, {})
        row["repeat_vehicle_count"] = repeat_counts.get(key, 0)
        row["hidden_grid_count"] = hidden_counts.get(row["corridor_name"], 0)
        row["junction_hotspot_count"] = 0
        row.update(_base_metrics(row))


def _apply_scores(rows: list[dict[str, Any]], total_dataset_days: int) -> list[dict[str, Any]]:
    score_inputs = [{**row, "hotspot_key": row["corridor_key"]} for row in rows]
    percentile_scores = calculate_percentile_scores(score_inputs, "total_records")
    for row in rows:
        metrics = {
            **row,
            "volume_score": percentile_scores.get(row["corridor_key"], 0),
        }
        score, breakdown = calculate_baseline_score(metrics, "corridor", total_dataset_days)
        row["corridor_risk_score"] = score
        row["risk_level"] = risk_level_from_score(score)
        row["score_breakdown"] = breakdown
    return rows


def generate_corridors(db: Session, dataset_id: UUID, total_dataset_days: int) -> list[dict[str, Any]]:
    base_sql = corridor_filtered_base_sql()
    rows = db.execute(
        text(
            f"""
            WITH base AS ({base_sql})
            SELECT
                group_key AS corridor_key,
                array_remove(array_agg(DISTINCT police_station), NULL) AS police_stations,
                count(*)::int AS total_records,
                count(DISTINCT created_date)::int AS active_days,
                avg(latitude) AS centroid_latitude,
                avg(longitude) AS centroid_longitude,
                avg(vehicle_obstruction_score) AS avg_vehicle_obstruction,
                avg(violation_severity_score) AS avg_violation_severity,
                avg(evidence_confidence_score) AS avg_evidence_confidence,
                count(*) FILTER (WHERE time_window = 'morning_peak')::int AS morning_peak_records,
                count(*) FILTER (WHERE is_weekend IS TRUE)::int AS weekend_records,
                count(*) FILTER (WHERE violation_count > 1)::int AS multi_violation_records
            FROM base
            GROUP BY group_key
            HAVING count(*) >= 50
            """
        ),
        {"dataset_id": str(dataset_id)},
    ).mappings().all()
    result = [dict(row) for row in rows]
    _hydrate_corridor_summaries(db, dataset_id, base_sql, result)
    return _apply_scores(result, total_dataset_days)


def update_corridor_geometry(db: Session, dataset_id: UUID) -> None:
    db.execute(
        text(
            """
            UPDATE corridor_intelligence
            SET centroid_geom = ST_SetSRID(ST_MakePoint(centroid_longitude, centroid_latitude), 4326)
            WHERE dataset_id = CAST(:dataset_id AS uuid)
              AND centroid_latitude BETWEEN 8 AND 38
              AND centroid_longitude BETWEEN 68 AND 98
            """
        ),
        {"dataset_id": str(dataset_id)},
    )


def get_latest_corridor_dataset_id(db: Session) -> UUID | None:
    row = (
        db.query(CorridorIntelligence.dataset_id)
        .group_by(CorridorIntelligence.dataset_id)
        .order_by(func.max(CorridorIntelligence.updated_at).desc())
        .first()
    )
    return row[0] if row else None


def list_corridors(
    db: Session,
    dataset_id: UUID | None,
    risk_level: str | None = None,
    limit: int = 50,
    offset: int = 0,
    sort_by: str = "corridor_risk_score",
    sort_order: str = "desc",
) -> CorridorListResponse:
    ensure_database_available(db)
    selected_dataset_id = dataset_id or get_latest_corridor_dataset_id(db)
    if selected_dataset_id is None:
        return CorridorListResponse(items=[], total=0, limit=limit, offset=offset)

    query = db.query(CorridorIntelligence).filter(CorridorIntelligence.dataset_id == selected_dataset_id)
    if risk_level:
        query = query.filter(CorridorIntelligence.risk_level == risk_level)

    total = query.count()
    sort_columns = {
        "corridor_risk_score": CorridorIntelligence.corridor_risk_score,
        "total_records": CorridorIntelligence.total_records,
        "active_days": CorridorIntelligence.active_days,
    }
    sort_column = sort_columns.get(sort_by, CorridorIntelligence.corridor_risk_score)
    query = query.order_by(sort_column.asc() if sort_order == "asc" else sort_column.desc())
    rows = query.offset(offset).limit(limit).all()
    return CorridorListResponse(
        items=[CorridorListItem.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


def get_corridor_detail(db: Session, corridor_id: UUID) -> CorridorDetailResponse:
    ensure_database_available(db)
    corridor = db.get(CorridorIntelligence, corridor_id)
    if corridor is None:
        raise HTTPException(status_code=404, detail="Corridor not found.")
    return CorridorDetailResponse.model_validate(corridor)
