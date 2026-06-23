from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CorridorListItem(BaseModel):
    id: UUID
    corridor_key: str
    corridor_name: str
    police_stations: list[str] | None = None
    total_records: int
    active_days: int
    records_per_active_day: float
    hidden_grid_count: int
    junction_hotspot_count: int
    corridor_risk_score: float
    risk_level: str
    centroid_latitude: float | None = None
    centroid_longitude: float | None = None

    model_config = ConfigDict(from_attributes=True)


class CorridorDetailResponse(CorridorListItem):
    avg_vehicle_obstruction: float
    avg_violation_severity: float
    avg_evidence_confidence: float
    morning_peak_records: int
    morning_peak_share: float
    weekend_records: int
    weekend_share: float
    top_vehicle_types: list[dict[str, Any]] | None = None
    top_violation_types: list[dict[str, Any]] | None = None
    time_window_summary: dict[str, int] | None = None
    score_breakdown: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime


class CorridorListResponse(BaseModel):
    items: list[CorridorListItem]
    total: int
    limit: int
    offset: int
