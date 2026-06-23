from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.database import ensure_database_available
from app.models.spatial_hotspot import SpatialHotspot
from app.schemas.hotspot import HotspotDetailResponse, HotspotListItem, HotspotListResponse
from app.services.spatial_aggregation import (
    fetch_count_summary,
    fetch_repeat_vehicle_counts,
    fetch_top_vehicle_types,
    fetch_top_violation_types,
)
from app.utils.corridor_extractor import display_corridor_name, extract_corridor_name
from app.utils.normalization import normalize_key
from app.utils.risk_scoring import calculate_baseline_score, calculate_percentile_scores, risk_level_from_score

GRID_PRECISION = 0.001


def _slug_sql(column_name: str) -> str:
    return f"trim(both '_' from regexp_replace(lower(coalesce({column_name}, 'unknown')), '[^a-z0-9]+', '_', 'g'))"


def _round(value: Any) -> float:
    return round(float(value or 0), 4)


def _share(part: int, total: int) -> float:
    return round(part / total, 4) if total else 0.0


def _records_per_day(total: int, active_days: int) -> float:
    return round(total / active_days, 2) if active_days else 0.0


def _apply_scores(rows: list[dict[str, Any]], hotspot_type: str, total_dataset_days: int) -> list[dict[str, Any]]:
    percentile_scores = calculate_percentile_scores(rows, "total_records")
    scored: list[dict[str, Any]] = []
    for row in rows:
        metrics = {**row, "volume_score": percentile_scores.get(row["hotspot_key"], 0)}
        score, breakdown = calculate_baseline_score(metrics, hotspot_type, total_dataset_days)
        row["baseline_risk_score"] = score
        row["risk_level"] = risk_level_from_score(score)
        row["score_breakdown"] = breakdown
        scored.append(row)
    return scored


def _base_metrics(row: dict[str, Any]) -> dict[str, Any]:
    total_records = int(row["total_records"] or 0)
    active_days = int(row["active_days"] or 0)
    morning_peak_records = int(row["morning_peak_records"] or 0)
    weekend_records = int(row["weekend_records"] or 0)
    multi_violation_records = int(row["multi_violation_records"] or 0)
    repeat_vehicle_count = int(row.get("repeat_vehicle_count") or 0)
    return {
        "total_records": total_records,
        "active_days": active_days,
        "records_per_active_day": _records_per_day(total_records, active_days),
        "first_seen_date": row["first_seen_date"],
        "last_seen_date": row["last_seen_date"],
        "latitude": _round(row["latitude"]) if row["latitude"] is not None else None,
        "longitude": _round(row["longitude"]) if row["longitude"] is not None else None,
        "avg_vehicle_obstruction": _round(row["avg_vehicle_obstruction"]),
        "avg_violation_severity": _round(row["avg_violation_severity"]),
        "avg_evidence_confidence": _round(row["avg_evidence_confidence"]),
        "morning_peak_records": morning_peak_records,
        "morning_peak_share": _share(morning_peak_records, total_records),
        "weekend_records": weekend_records,
        "weekend_share": _share(weekend_records, total_records),
        "multi_violation_records": multi_violation_records,
        "multi_violation_share": _share(multi_violation_records, total_records),
        "repeat_vehicle_count": repeat_vehicle_count,
        "repeat_vehicle_share": _share(repeat_vehicle_count, total_records),
        "approved_records": int(row["approved_records"] or 0),
        "rejected_records": int(row["rejected_records"] or 0),
        "unvalidated_records": int(row["unvalidated_records"] or 0),
    }


def _junction_base_sql() -> str:
    police_key = _slug_sql("police_station")
    junction_key = _slug_sql("junction_name")
    return f"""
        SELECT
            cleaned.id AS cleaned_record_id,
            concat('junction:', {police_key}, ':', {junction_key}) AS group_key,
            cleaned.*
        FROM violation_records_cleaned cleaned
        WHERE cleaned.dataset_id = CAST(:dataset_id AS uuid)
          AND cleaned.is_named_junction IS TRUE
          AND cleaned.junction_name IS NOT NULL
          AND btrim(cleaned.junction_name) <> ''
    """


def _hidden_base_sql() -> str:
    police_key = _slug_sql("police_station")
    grid_id = (
        "to_char(floor(cleaned.latitude / 0.001) * 0.001, 'FM999990.000')"
        " || '_' || "
        "to_char(floor(cleaned.longitude / 0.001) * 0.001, 'FM999990.000')"
    )
    return f"""
        SELECT
            cleaned.id AS cleaned_record_id,
            {grid_id} AS grid_id,
            concat('hidden_grid:', {police_key}, ':', {grid_id}) AS group_key,
            cleaned.*
        FROM violation_records_cleaned cleaned
        WHERE cleaned.dataset_id = CAST(:dataset_id AS uuid)
          AND cleaned.is_named_junction IS FALSE
          AND cleaned.latitude BETWEEN 8 AND 38
          AND cleaned.longitude BETWEEN 68 AND 98
    """


def _hydrate_common_summaries(db: Session, dataset_id: UUID, base_sql: str, rows: list[dict[str, Any]]) -> None:
    top_vehicles = fetch_top_vehicle_types(db, dataset_id, base_sql)
    top_violations = fetch_top_violation_types(db, dataset_id, base_sql)
    time_summary = fetch_count_summary(db, dataset_id, base_sql, "time_window")
    day_summary = fetch_count_summary(db, dataset_id, base_sql, "day_name")
    repeat_counts = fetch_repeat_vehicle_counts(db, dataset_id, base_sql)
    for row in rows:
        key = row["hotspot_key"]
        row["top_vehicle_types"] = top_vehicles.get(key, [])
        row["top_violation_types"] = top_violations.get(key, [])
        row["time_window_summary"] = time_summary.get(key, {})
        row["day_of_week_summary"] = day_summary.get(key, {})
        row["repeat_vehicle_count"] = repeat_counts.get(key, 0)
        metrics = _base_metrics(row)
        row.update(metrics)


def generate_junction_hotspots(db: Session, dataset_id: UUID, total_dataset_days: int) -> list[dict[str, Any]]:
    base_sql = _junction_base_sql()
    rows = db.execute(
        text(
            f"""
            WITH base AS ({base_sql})
            SELECT
                group_key AS hotspot_key,
                'junction' AS hotspot_type,
                junction_name AS display_name,
                police_station,
                junction_name,
                NULL::text AS corridor_name,
                NULL::text AS grid_id,
                NULL::text AS grid_resolution,
                avg(latitude) AS latitude,
                avg(longitude) AS longitude,
                count(*)::int AS total_records,
                count(DISTINCT created_date)::int AS active_days,
                min(created_date) AS first_seen_date,
                max(created_date) AS last_seen_date,
                avg(vehicle_obstruction_score) AS avg_vehicle_obstruction,
                avg(violation_severity_score) AS avg_violation_severity,
                avg(evidence_confidence_score) AS avg_evidence_confidence,
                count(*) FILTER (WHERE time_window = 'morning_peak')::int AS morning_peak_records,
                count(*) FILTER (WHERE is_weekend IS TRUE)::int AS weekend_records,
                count(*) FILTER (WHERE violation_count > 1)::int AS multi_violation_records,
                count(*) FILTER (WHERE validation_status = 'approved')::int AS approved_records,
                count(*) FILTER (WHERE validation_status = 'rejected')::int AS rejected_records,
                count(*) FILTER (WHERE validation_status = 'unvalidated')::int AS unvalidated_records
            FROM base
            GROUP BY group_key, police_station, junction_name
            HAVING count(*) >= 20
            """
        ),
        {"dataset_id": str(dataset_id)},
    ).mappings().all()
    result = [dict(row) for row in rows]
    _hydrate_common_summaries(db, dataset_id, base_sql, result)
    return _apply_scores(result, "junction", total_dataset_days)


def _hidden_display_name(location_key: str | None, police_station: str | None, grid_id: str) -> tuple[str, str | None]:
    corridor_key = extract_corridor_name(location_key)
    if corridor_key and corridor_key != "unknown_corridor":
        corridor_name = display_corridor_name(corridor_key)
        return f"Hidden Grid near {corridor_name}", corridor_name
    if location_key:
        tokens = [token for token in normalize_key(location_key).split("_") if token][:5]
        if tokens:
            return f"Hidden Grid near {' '.join(token.capitalize() for token in tokens)}", None
    return f"Hidden Grid - {police_station or 'Unknown'} - {grid_id}", None


def _fetch_top_location_by_hidden_key(db: Session, dataset_id: UUID, base_sql: str) -> dict[str, str]:
    rows = db.execute(
        text(
            f"""
            WITH base AS ({base_sql}),
            ranked AS (
                SELECT group_key, normalized_location_text, count(*) AS count,
                       row_number() OVER (PARTITION BY group_key ORDER BY count(*) DESC) AS rank
                FROM base
                WHERE normalized_location_text IS NOT NULL
                  AND btrim(normalized_location_text) <> ''
                GROUP BY group_key, normalized_location_text
            )
            SELECT group_key, normalized_location_text
            FROM ranked
            WHERE rank = 1
            """
        ),
        {"dataset_id": str(dataset_id)},
    ).mappings().all()
    return {str(row["group_key"]): str(row["normalized_location_text"]) for row in rows}


def generate_hidden_grid_hotspots(db: Session, dataset_id: UUID, total_dataset_days: int) -> list[dict[str, Any]]:
    base_sql = _hidden_base_sql()
    rows = db.execute(
        text(
            f"""
            WITH base AS ({base_sql})
            SELECT
                group_key AS hotspot_key,
                'hidden_grid' AS hotspot_type,
                NULL::text AS display_name,
                police_station,
                NULL::text AS junction_name,
                NULL::text AS corridor_name,
                grid_id,
                '0.001_degree' AS grid_resolution,
                avg(latitude) AS latitude,
                avg(longitude) AS longitude,
                count(*)::int AS total_records,
                count(DISTINCT created_date)::int AS active_days,
                min(created_date) AS first_seen_date,
                max(created_date) AS last_seen_date,
                avg(vehicle_obstruction_score) AS avg_vehicle_obstruction,
                avg(violation_severity_score) AS avg_violation_severity,
                avg(evidence_confidence_score) AS avg_evidence_confidence,
                count(*) FILTER (WHERE time_window = 'morning_peak')::int AS morning_peak_records,
                count(*) FILTER (WHERE is_weekend IS TRUE)::int AS weekend_records,
                count(*) FILTER (WHERE violation_count > 1)::int AS multi_violation_records,
                count(*) FILTER (WHERE validation_status = 'approved')::int AS approved_records,
                count(*) FILTER (WHERE validation_status = 'rejected')::int AS rejected_records,
                count(*) FILTER (WHERE validation_status = 'unvalidated')::int AS unvalidated_records
            FROM base
            GROUP BY group_key, police_station, grid_id
            HAVING count(*) >= 15
               AND count(DISTINCT created_date) >= 3
            """
        ),
        {"dataset_id": str(dataset_id)},
    ).mappings().all()
    result = [dict(row) for row in rows]
    _hydrate_common_summaries(db, dataset_id, base_sql, result)
    top_locations = _fetch_top_location_by_hidden_key(db, dataset_id, base_sql)
    for row in result:
        display_name, corridor_name = _hidden_display_name(top_locations.get(row["hotspot_key"]), row["police_station"], row["grid_id"])
        row["display_name"] = display_name
        row["corridor_name"] = corridor_name
    return _apply_scores(result, "hidden_grid", total_dataset_days)


def update_spatial_hotspot_geometry(db: Session, dataset_id: UUID) -> None:
    db.execute(
        text(
            """
            UPDATE spatial_hotspots
            SET centroid_geom = ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)
            WHERE dataset_id = CAST(:dataset_id AS uuid)
              AND latitude BETWEEN 8 AND 38
              AND longitude BETWEEN 68 AND 98
            """
        ),
        {"dataset_id": str(dataset_id)},
    )
    db.execute(
        text(
            """
            WITH grid_values AS (
                SELECT
                    id,
                    split_part(grid_id, '_', 1)::double precision AS grid_lat,
                    split_part(grid_id, '_', 2)::double precision AS grid_lon
                FROM spatial_hotspots
                WHERE dataset_id = CAST(:dataset_id AS uuid)
                  AND hotspot_type = 'hidden_grid'
                  AND grid_id IS NOT NULL
            )
            UPDATE spatial_hotspots hotspots
            SET area_geom = ST_SetSRID(
                ST_MakePolygon(
                    ST_MakeLine(ARRAY[
                        ST_MakePoint(grid_values.grid_lon, grid_values.grid_lat),
                        ST_MakePoint(grid_values.grid_lon + 0.001, grid_values.grid_lat),
                        ST_MakePoint(grid_values.grid_lon + 0.001, grid_values.grid_lat + 0.001),
                        ST_MakePoint(grid_values.grid_lon, grid_values.grid_lat + 0.001),
                        ST_MakePoint(grid_values.grid_lon, grid_values.grid_lat)
                    ])
                ),
                4326
            )
            FROM grid_values
            WHERE hotspots.id = grid_values.id
            """
        ),
        {"dataset_id": str(dataset_id)},
    )


def get_latest_spatial_dataset_id(db: Session) -> UUID | None:
    row = (
        db.query(SpatialHotspot.dataset_id)
        .group_by(SpatialHotspot.dataset_id)
        .order_by(func.max(SpatialHotspot.updated_at).desc())
        .first()
    )
    return row[0] if row else None


def list_hotspots(
    db: Session,
    dataset_id: UUID | None,
    hotspot_type: str = "all",
    risk_level: str | None = None,
    police_station: str | None = None,
    limit: int = 50,
    offset: int = 0,
    sort_by: str = "baseline_risk_score",
    sort_order: str = "desc",
) -> HotspotListResponse:
    ensure_database_available(db)
    selected_dataset_id = dataset_id or get_latest_spatial_dataset_id(db)
    if selected_dataset_id is None:
        return HotspotListResponse(items=[], total=0, limit=limit, offset=offset)

    query = db.query(SpatialHotspot).filter(SpatialHotspot.dataset_id == selected_dataset_id)
    if hotspot_type != "all":
        query = query.filter(SpatialHotspot.hotspot_type == hotspot_type)
    if risk_level:
        query = query.filter(SpatialHotspot.risk_level == risk_level)
    if police_station:
        query = query.filter(SpatialHotspot.police_station == police_station)

    total = query.count()
    sort_columns = {
        "baseline_risk_score": SpatialHotspot.baseline_risk_score,
        "total_records": SpatialHotspot.total_records,
        "active_days": SpatialHotspot.active_days,
    }
    sort_column = sort_columns.get(sort_by, SpatialHotspot.baseline_risk_score)
    query = query.order_by(sort_column.asc() if sort_order == "asc" else sort_column.desc())
    rows = query.offset(offset).limit(limit).all()
    return HotspotListResponse(
        items=[HotspotListItem.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


def get_hotspot_detail(db: Session, hotspot_id: UUID) -> HotspotDetailResponse:
    ensure_database_available(db)
    hotspot = db.get(SpatialHotspot, hotspot_id)
    if hotspot is None:
        raise HTTPException(status_code=404, detail="Hotspot not found.")
    return HotspotDetailResponse.model_validate(hotspot)
