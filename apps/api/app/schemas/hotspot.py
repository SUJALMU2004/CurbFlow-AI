from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class HotspotListItem(BaseModel):
    id: UUID
    hotspot_key: str
    hotspot_type: str
    display_name: str
    police_station: str | None = None
    junction_name: str | None = None
    corridor_name: str | None = None
    grid_id: str | None = None
    total_records: int
    active_days: int
    records_per_active_day: float
    baseline_risk_score: float
    risk_level: str
    latitude: float | None = None
    longitude: float | None = None
    morning_peak_share: float
    top_vehicle_types: list[dict[str, Any]] | None = None
    top_violation_types: list[dict[str, Any]] | None = None

    model_config = ConfigDict(from_attributes=True)


class HotspotDetailResponse(HotspotListItem):
    grid_resolution: str | None = None
    first_seen_date: date | None = None
    last_seen_date: date | None = None
    avg_vehicle_obstruction: float
    avg_violation_severity: float
    avg_evidence_confidence: float
    morning_peak_records: int
    weekend_records: int
    weekend_share: float
    multi_violation_records: int
    multi_violation_share: float
    repeat_vehicle_count: int
    repeat_vehicle_share: float
    approved_records: int
    rejected_records: int
    unvalidated_records: int
    time_window_summary: dict[str, int] | None = None
    day_of_week_summary: dict[str, int] | None = None
    score_breakdown: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime


class HotspotListResponse(BaseModel):
    items: list[HotspotListItem]
    total: int
    limit: int
    offset: int


class HiddenBottleneckListItem(HotspotListItem):
    pass
