from __future__ import annotations

from datetime import date, timedelta
import uuid
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.hotspot_daily_feature import HotspotDailyFeature
from app.models.spatial_hotspot import SpatialHotspot
from app.services.hotspot_record_mapping_service import fetch_daily_cleaned_observations
from app.utils.prediction_math import clamp, safe_divide
from app.utils.time_window_labels import TIME_WINDOWS

CHUNK_SIZE = 25000


def date_range(start: date, end: date) -> list[date]:
    days = (end - start).days
    return [start + timedelta(days=index) for index in range(days + 1)]


def eligible_hotspots(db: Session, dataset_id) -> list[SpatialHotspot]:
    return (
        db.query(SpatialHotspot)
        .filter(
            SpatialHotspot.dataset_id == dataset_id,
            SpatialHotspot.hotspot_type.in_(["junction", "hidden_grid"]),
            (SpatialHotspot.active_days >= 3) | (SpatialHotspot.total_records >= 10),
        )
        .order_by(SpatialHotspot.hotspot_type.asc(), SpatialHotspot.baseline_risk_score.desc(), SpatialHotspot.id.asc())
        .all()
    )


def existing_feature_count(db: Session, dataset_id, date_min: date, date_max: date, hotspot_count: int) -> int:
    expected_dates = (date_max - date_min).days + 1
    expected = expected_dates * hotspot_count
    actual = int(
        db.query(func.count(HotspotDailyFeature.id))
        .filter(
            HotspotDailyFeature.dataset_id == dataset_id,
            HotspotDailyFeature.feature_date >= date_min,
            HotspotDailyFeature.feature_date <= date_max,
        )
        .scalar()
        or 0
    )
    return actual if actual == expected else 0


def build_hotspot_daily_features(
    db: Session,
    dataset_id,
    date_min: date,
    date_max: date,
    force: bool = True,
) -> int:
    hotspots = eligible_hotspots(db, dataset_id)
    if not hotspots:
        return 0
    reusable = existing_feature_count(db, dataset_id, date_min, date_max, len(hotspots))
    if reusable:
        return reusable

    db.query(HotspotDailyFeature).filter(HotspotDailyFeature.dataset_id == dataset_id).delete(synchronize_session=False)
    db.commit()

    observations = fetch_daily_cleaned_observations(db, dataset_id)
    rows: list[dict[str, Any]] = []
    total_inserted = 0
    all_dates = date_range(date_min, date_max)
    for hotspot in hotspots:
        hotspot_rows = _build_hotspot_rows(hotspot, all_dates, observations)
        for row in hotspot_rows:
            rows.append(row)
            if len(rows) >= CHUNK_SIZE:
                db.bulk_insert_mappings(HotspotDailyFeature, rows)
                total_inserted += len(rows)
                rows.clear()
                db.commit()
    if rows:
        db.bulk_insert_mappings(HotspotDailyFeature, rows)
        total_inserted += len(rows)
        db.commit()
    return total_inserted


def _build_hotspot_rows(
    hotspot: SpatialHotspot,
    all_dates: list[date],
    observations: dict[tuple[str, str], dict[str, Any]],
) -> list[dict[str, Any]]:
    previous_rows: list[dict[str, Any]] = []
    first_seen: date | None = None
    last_activity: date | None = None
    result: list[dict[str, Any]] = []
    for feature_date in all_dates:
        observed = observations.get((hotspot.hotspot_key, str(feature_date)), {})
        record_count = int(observed.get("observed_record_count") or 0)
        exploded_count = int(observed.get("observed_exploded_violation_count") or 0)
        if record_count > 0:
            first_seen = first_seen or feature_date
            last_activity = feature_date
        time_counts = {
            window: int(observed.get(f"{window}_records") or 0)
            for window in TIME_WINDOWS
        }
        base_row = {
            "id": uuid.uuid4(),
            "dataset_id": hotspot.dataset_id,
            "spatial_hotspot_id": hotspot.id,
            "feature_date": feature_date,
            "hotspot_type": hotspot.hotspot_type,
            "hotspot_key": hotspot.hotspot_key,
            "display_name": hotspot.display_name,
            "police_station": hotspot.police_station,
            "observed_record_count": record_count,
            "observed_exploded_violation_count": exploded_count,
            "avg_vehicle_obstruction": _observed_average(observed, "avg_vehicle_obstruction", record_count),
            "avg_violation_severity": _observed_average(observed, "avg_violation_severity", record_count),
            "avg_evidence_confidence": _observed_average(observed, "avg_evidence_confidence", record_count),
            "avg_multi_violation_complexity": _observed_average(observed, "avg_multi_violation_complexity", record_count),
            "multi_violation_count": int(observed.get("multi_violation_count") or 0),
            "repeat_vehicle_count": int(observed.get("repeat_vehicle_count") or 0),
            "unique_vehicle_count": int(observed.get("unique_vehicle_count") or 0),
            "time_window_summary": time_counts,
            "day_of_week": feature_date.weekday(),
            "day_name": feature_date.strftime("%A"),
            "is_weekend": feature_date.weekday() >= 5,
            "month": feature_date.month,
            "week_of_year": feature_date.isocalendar().week,
            "days_since_first_seen": (feature_date - first_seen).days if first_seen else None,
            "days_since_last_activity": (feature_date - last_activity).days if last_activity else None,
            **{f"{window}_records": count for window, count in time_counts.items()},
        }
        base_row["multi_violation_share"] = round(safe_divide(base_row["multi_violation_count"], record_count), 4)
        base_row["repeat_vehicle_share"] = round(safe_divide(base_row["repeat_vehicle_count"], record_count), 4)
        base_row.update(_rolling_features(previous_rows, feature_date))
        result.append(base_row)
        previous_rows.append(base_row)
    return result


def target_feature_from_history(
    hotspot: SpatialHotspot,
    history_rows: list[Any],
    target_date: date,
) -> dict[str, Any]:
    previous = [_feature_to_dict(row) for row in history_rows if _value(row, "feature_date") < target_date]
    target_stub = {
        "dataset_id": hotspot.dataset_id,
        "spatial_hotspot_id": hotspot.id,
        "feature_date": target_date,
        "hotspot_type": hotspot.hotspot_type,
        "hotspot_key": hotspot.hotspot_key,
        "display_name": hotspot.display_name,
        "police_station": hotspot.police_station,
        "observed_record_count": 0,
        "observed_exploded_violation_count": 0,
        "time_window_summary": {},
        "day_of_week": target_date.weekday(),
        "day_name": target_date.strftime("%A"),
        "is_weekend": target_date.weekday() >= 5,
        "month": target_date.month,
        "week_of_year": target_date.isocalendar().week,
    }
    target_stub.update(_rolling_features(previous, target_date))
    target_stub["all_time_window_shares"] = _time_window_shares(previous, _sum_records(previous))
    return target_stub


def _feature_to_dict(row: Any) -> dict[str, Any]:
    return {
        "feature_date": _value(row, "feature_date"),
        "observed_record_count": _value(row, "observed_record_count"),
        "avg_vehicle_obstruction": _value(row, "avg_vehicle_obstruction"),
        "avg_violation_severity": _value(row, "avg_violation_severity"),
        "avg_evidence_confidence": _value(row, "avg_evidence_confidence"),
        "multi_violation_share": _value(row, "multi_violation_share"),
        **{f"{window}_records": _value(row, f"{window}_records") for window in TIME_WINDOWS},
    }


def _value(row: Any, key: str) -> Any:
    if isinstance(row, dict):
        return row[key]
    if hasattr(row, "_mapping"):
        return row._mapping[key]
    return getattr(row, key)


def _observed_average(observed: dict[str, Any], key: str, record_count: int) -> float:
    return round(float(observed.get(key) or 0), 4) if record_count else 0.0


def _rolling_features(previous_rows: list[dict[str, Any]], feature_date: date) -> dict[str, Any]:
    prev_1 = _rows_since(previous_rows, feature_date, 1)
    prev_3 = _rows_since(previous_rows, feature_date, 3)
    prev_7 = _rows_since(previous_rows, feature_date, 7)
    prev_14 = _rows_since(previous_rows, feature_date, 14)
    prev_28 = _rows_since(previous_rows, feature_date, 28)
    records_prev_1d = _sum_records(prev_1)
    records_prev_3d = _sum_records(prev_3)
    records_prev_7d = _sum_records(prev_7)
    records_prev_14d = _sum_records(prev_14)
    records_prev_28d = _sum_records(prev_28)
    avg_records_7d = safe_divide(records_prev_7d, 7)
    avg_records_28d = safe_divide(records_prev_28d, 28)
    avg_records_3d = safe_divide(records_prev_3d, 3)
    avg_records_14d = safe_divide(records_prev_14d, 14)
    same_weekday = [row for row in previous_rows if row["feature_date"].weekday() == feature_date.weekday()]
    same_weekday_4w = same_weekday[-4:]
    time_7 = _time_window_shares(prev_7, records_prev_7d)
    time_28 = _time_window_shares(prev_28, records_prev_28d)
    avg_28 = _weighted_averages(prev_28, records_prev_28d)
    return {
        "records_prev_1d": records_prev_1d,
        "records_prev_3d": records_prev_3d,
        "records_prev_7d": records_prev_7d,
        "records_prev_14d": records_prev_14d,
        "records_prev_28d": records_prev_28d,
        "avg_records_3d": round(avg_records_3d, 4),
        "avg_records_7d": round(avg_records_7d, 4),
        "avg_records_14d": round(avg_records_14d, 4),
        "avg_records_28d": round(avg_records_28d, 4),
        "active_days_prev_7d": _active_days(prev_7),
        "active_days_prev_14d": _active_days(prev_14),
        "active_days_prev_28d": _active_days(prev_28),
        "same_weekday_avg_4w": round(safe_divide(_sum_records(same_weekday_4w), len(same_weekday_4w)), 4),
        "same_weekday_avg_all": round(safe_divide(_sum_records(same_weekday), len(same_weekday)), 4),
        "same_weekday_active_rate_4w": round(safe_divide(_active_days(same_weekday_4w), len(same_weekday_4w)), 4),
        "recent_trend_7_vs_28": round(clamp(safe_divide(avg_records_7d, max(avg_records_28d, 0.1), 1.0), 0.25, 3.0), 4),
        "recent_trend_3_vs_14": round(clamp(safe_divide(avg_records_3d, max(avg_records_14d, 0.1), 1.0), 0.25, 3.0), 4),
        **{f"{window}_share_7d": time_7[window] for window in TIME_WINDOWS},
        **{f"{window}_share_28d": time_28[window] for window in TIME_WINDOWS},
        **avg_28,
    }


def _rows_since(rows: list[dict[str, Any]], feature_date: date, days: int) -> list[dict[str, Any]]:
    start = feature_date - timedelta(days=days)
    return [row for row in rows if start <= row["feature_date"] < feature_date]


def _sum_records(rows: list[dict[str, Any]]) -> int:
    return sum(int(row["observed_record_count"] or 0) for row in rows)


def _active_days(rows: list[dict[str, Any]]) -> int:
    return sum(1 for row in rows if int(row["observed_record_count"] or 0) > 0)


def _time_window_shares(rows: list[dict[str, Any]], total_records: int) -> dict[str, float]:
    return {
        window: round(safe_divide(sum(int(row.get(f"{window}_records") or 0) for row in rows), total_records), 4)
        for window in TIME_WINDOWS
    }


def _weighted_averages(rows: list[dict[str, Any]], total_records: int) -> dict[str, float]:
    def weighted(column: str) -> float:
        return round(
            safe_divide(
                sum(float(row.get(column) or 0) * int(row["observed_record_count"] or 0) for row in rows),
                total_records,
            ),
            4,
        )

    return {
        "avg_obstruction_28d": weighted("avg_vehicle_obstruction"),
        "avg_severity_28d": weighted("avg_violation_severity"),
        "avg_evidence_28d": weighted("avg_evidence_confidence"),
        "avg_multi_violation_share_28d": round(
            safe_divide(
                sum(float(row.get("multi_violation_share") or 0) * int(row["observed_record_count"] or 0) for row in rows),
                total_records,
            ),
            4,
        ),
    }
