from __future__ import annotations

from collections import defaultdict
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session


def _share(count: int, total: int) -> float:
    return round(count / total, 4) if total else 0.0


def rows_to_top_summary(rows: list[dict[str, Any]], limit: int = 5) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    totals: dict[str, int] = defaultdict(int)
    for row in rows:
        key = str(row["group_key"])
        count = int(row["count"] or 0)
        grouped[key].append({"type": row["type"] or "unknown", "count": count})
        totals[key] += count
    summaries: dict[str, list[dict[str, Any]]] = {}
    for key, items in grouped.items():
        ordered = sorted(items, key=lambda item: item["count"], reverse=True)[:limit]
        summaries[key] = [
            {**item, "share": _share(int(item["count"]), totals[key])}
            for item in ordered
        ]
    return summaries


def rows_to_count_summary(rows: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    summaries: dict[str, dict[str, int]] = defaultdict(dict)
    for row in rows:
        summaries[str(row["group_key"])][str(row["type"] or "unknown")] = int(row["count"] or 0)
    return dict(summaries)


def rows_to_int_map(rows: list[dict[str, Any]], value_key: str = "count") -> dict[str, int]:
    return {str(row["group_key"]): int(row[value_key] or 0) for row in rows}


def fetch_top_vehicle_types(db: Session, dataset_id: UUID, base_sql: str) -> dict[str, list[dict[str, Any]]]:
    rows = db.execute(
        text(
            f"""
            WITH base AS ({base_sql})
            SELECT group_key, COALESCE(effective_vehicle_type, 'unknown') AS type, count(*) AS count
            FROM base
            GROUP BY group_key, COALESCE(effective_vehicle_type, 'unknown')
            ORDER BY group_key, count(*) DESC
            """
        ),
        {"dataset_id": str(dataset_id)},
    ).mappings().all()
    return rows_to_top_summary([dict(row) for row in rows])


def fetch_top_violation_types(db: Session, dataset_id: UUID, base_sql: str) -> dict[str, list[dict[str, Any]]]:
    rows = db.execute(
        text(
            f"""
            WITH base AS ({base_sql})
            SELECT base.group_key, exploded.normalized_violation_type AS type, count(*) AS count
            FROM base
            JOIN violation_types_exploded exploded
              ON exploded.cleaned_record_id = base.cleaned_record_id
            GROUP BY base.group_key, exploded.normalized_violation_type
            ORDER BY base.group_key, count(*) DESC
            """
        ),
        {"dataset_id": str(dataset_id)},
    ).mappings().all()
    return rows_to_top_summary([dict(row) for row in rows])


def fetch_count_summary(db: Session, dataset_id: UUID, base_sql: str, column_name: str) -> dict[str, dict[str, int]]:
    rows = db.execute(
        text(
            f"""
            WITH base AS ({base_sql})
            SELECT group_key, COALESCE({column_name}::text, 'unknown') AS type, count(*) AS count
            FROM base
            GROUP BY group_key, COALESCE({column_name}::text, 'unknown')
            ORDER BY group_key, count(*) DESC
            """
        ),
        {"dataset_id": str(dataset_id)},
    ).mappings().all()
    return rows_to_count_summary([dict(row) for row in rows])


def fetch_repeat_vehicle_counts(db: Session, dataset_id: UUID, base_sql: str) -> dict[str, int]:
    rows = db.execute(
        text(
            f"""
            WITH base AS ({base_sql}),
            repeated AS (
                SELECT group_key, anonymized_vehicle_id, count(*) AS vehicle_records
                FROM base
                WHERE anonymized_vehicle_id IS NOT NULL
                  AND btrim(anonymized_vehicle_id) <> ''
                GROUP BY group_key, anonymized_vehicle_id
                HAVING count(*) > 1
            )
            SELECT group_key, sum(vehicle_records)::int AS count
            FROM repeated
            GROUP BY group_key
            """
        ),
        {"dataset_id": str(dataset_id)},
    ).mappings().all()
    return rows_to_int_map([dict(row) for row in rows])
