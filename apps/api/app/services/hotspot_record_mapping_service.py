from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.hotspot_service import _hidden_base_sql, _junction_base_sql


def fetch_daily_cleaned_observations(db: Session, dataset_id: UUID) -> dict[tuple[str, str], dict[str, Any]]:
    return _fetch_daily_observations(db, dataset_id, _junction_base_sql()) | _fetch_daily_observations(db, dataset_id, _hidden_base_sql())


def _fetch_daily_observations(db: Session, dataset_id: UUID, base_sql: str) -> dict[tuple[str, str], dict[str, Any]]:
    rows = db.execute(
        text(
            f"""
            WITH base AS ({base_sql}),
            dated_base AS (
                SELECT
                    base.*,
                    COALESCE((base.created_datetime_utc AT TIME ZONE 'UTC')::date, base.created_date) AS feature_date
                FROM base
                WHERE COALESCE((base.created_datetime_utc AT TIME ZONE 'UTC')::date, base.created_date) IS NOT NULL
            ),
            repeat_daily AS (
                SELECT group_key, feature_date, count(*)::int AS repeat_vehicle_count
                FROM (
                    SELECT group_key, feature_date, anonymized_vehicle_id, count(*) AS vehicle_records
                    FROM dated_base
                    WHERE anonymized_vehicle_id IS NOT NULL
                      AND btrim(anonymized_vehicle_id) <> ''
                    GROUP BY group_key, feature_date, anonymized_vehicle_id
                    HAVING count(*) > 1
                ) repeated
                GROUP BY group_key, feature_date
            )
            SELECT
                dated_base.group_key,
                dated_base.feature_date AS created_date,
                count(*)::int AS observed_record_count,
                count(*)::int AS observed_exploded_violation_count,
                avg(dated_base.vehicle_obstruction_score)::float AS avg_vehicle_obstruction,
                avg(dated_base.violation_severity_score)::float AS avg_violation_severity,
                avg(dated_base.evidence_confidence_score)::float AS avg_evidence_confidence,
                avg(dated_base.multi_violation_complexity)::float AS avg_multi_violation_complexity,
                count(*) FILTER (WHERE dated_base.violation_count > 1)::int AS multi_violation_count,
                count(DISTINCT dated_base.anonymized_vehicle_id)::int AS unique_vehicle_count,
                COALESCE(max(repeat_daily.repeat_vehicle_count), 0)::int AS repeat_vehicle_count,
                count(*) FILTER (WHERE dated_base.time_window = 'late_night')::int AS late_night_records,
                count(*) FILTER (WHERE dated_base.time_window = 'early_morning')::int AS early_morning_records,
                count(*) FILTER (WHERE dated_base.time_window = 'morning_peak')::int AS morning_peak_records,
                count(*) FILTER (WHERE dated_base.time_window = 'afternoon')::int AS afternoon_records,
                count(*) FILTER (WHERE dated_base.time_window = 'evening')::int AS evening_records,
                count(*) FILTER (WHERE dated_base.time_window = 'night')::int AS night_records
            FROM dated_base
            LEFT JOIN repeat_daily
              ON repeat_daily.group_key = dated_base.group_key
             AND repeat_daily.feature_date = dated_base.feature_date
            GROUP BY dated_base.group_key, dated_base.feature_date
            """
        ),
        {"dataset_id": str(dataset_id)},
    ).mappings().all()
    observed = {
        (str(row["group_key"]), str(row["created_date"])): dict(row)
        for row in rows
    }
    return observed
