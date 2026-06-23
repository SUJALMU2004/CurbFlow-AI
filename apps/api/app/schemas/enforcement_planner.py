from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

RiskLevel = Literal["low", "moderate", "high", "critical"]
PriorityLevel = Literal["monitor", "priority_watch", "high_priority", "urgent_priority"]
PlanningMode = Literal["balanced", "risk_first", "hidden_bottleneck_first", "high_confidence_first"]
TimeWindow = Literal["late_night", "early_morning", "morning_peak", "afternoon", "evening", "night"]


class PlannerConfig(BaseModel):
    prediction_run_id: UUID | None = None
    planning_mode: PlanningMode = "balanced"
    risk_levels: list[RiskLevel] = Field(default_factory=lambda: ["high", "critical"])
    max_items: int = Field(default=50, ge=1, le=500)
    planning_units: int = Field(default=6, ge=1, le=50)
    max_items_per_unit: int = Field(default=8, ge=1, le=50)
    include_hidden_bottlenecks: bool = True
    hidden_min_share: float = Field(default=0.30, ge=0, le=1)
    min_confidence_score: float = Field(default=0, ge=0, le=100)
    police_station: str | None = None
    time_windows: list[TimeWindow] = Field(default_factory=list)
    allow_moderate_fallback: bool = False

    @field_validator("risk_levels")
    @classmethod
    def risk_levels_not_empty(cls, value: list[RiskLevel]) -> list[RiskLevel]:
        if not value:
            raise ValueError("At least one risk level is required.")
        return value


class GenerateEnforcementPlanRequest(PlannerConfig):
    force: bool = True


class GenerateEnforcementPlanResponse(BaseModel):
    plan_run_id: UUID
    dataset_id: UUID
    prediction_run_id: UUID
    status: str
    plan_date: date
    planning_mode: str
    config_hash: str
    effective_max_items: int
    planning_units_created: int
    total_selected_items: int
    junction_items: int
    hidden_grid_items: int
    urgent_priority_items: int
    high_priority_items: int
    priority_watch_items: int
    monitor_items: int
    predicted_records_covered: float
    average_eps: float
    average_pics_f: float
    average_confidence: float
    top_police_station: str | None = None
    top_time_window_label: str | None = None
    message: str


class EnforcementPlanRunResponse(BaseModel):
    id: UUID
    dataset_id: UUID
    prediction_run_id: UUID
    planner_name: str
    planner_version: str
    plan_date: date
    planning_mode: str
    config_hash: str
    status: str
    message: str | None = None
    error_message: str | None = None
    config_json: dict[str, Any] | None = None
    summary_json: dict[str, Any] | None = None
    max_items: int
    effective_max_items: int
    planning_units_requested: int
    max_items_per_unit: int
    planning_units_created: int
    total_selected_items: int
    junction_items: int
    hidden_grid_items: int
    urgent_priority_items: int
    high_priority_items: int
    priority_watch_items: int
    monitor_items: int
    predicted_records_covered: float
    average_eps: float
    average_pics_f: float
    average_confidence: float
    top_police_station: str | None = None
    top_time_window: str | None = None
    top_time_window_label: str | None = None
    started_at: datetime
    completed_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EnforcementPlanRunListResponse(BaseModel):
    items: list[EnforcementPlanRunResponse]
    total: int
    limit: int
    offset: int


class EnforcementPlanUnitResponse(BaseModel):
    id: UUID
    plan_run_id: UUID
    dataset_id: UUID
    prediction_run_id: UUID
    unit_number: int
    unit_label: str
    police_station: str
    recommended_time_window: str
    recommended_time_window_label: str
    item_count: int
    predicted_records_covered: float
    total_eps: float
    average_eps: float
    average_pics_f: float
    average_confidence: float
    top_zone_names: list[str] | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EnforcementPlanItemResponse(BaseModel):
    id: UUID
    plan_run_id: UUID
    plan_unit_id: UUID | None = None
    dataset_id: UUID
    prediction_run_id: UUID
    prediction_id: UUID
    spatial_hotspot_id: UUID
    plan_date: date
    hotspot_type: str
    display_name: str
    police_station: str
    latitude: float | None = None
    longitude: float | None = None
    eps_score: float
    priority_level: str
    priority_label: str
    pics_f_score: float
    predicted_record_count: float
    confidence_score: float
    baseline_risk_score: float
    recommended_time_window: str
    recommended_time_window_label: str
    secondary_time_window: str | None = None
    secondary_time_window_label: str | None = None
    action_type: str
    action_label: str
    reason_json: dict[str, Any] | None = None
    reason_text: str | None = None
    recommendation_text: str | None = None
    rank_overall: int | None = None
    rank_within_unit: int | None = None
    sequence_order: int | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EnforcementPlanItemListResponse(BaseModel):
    items: list[EnforcementPlanItemResponse]
    total: int
    limit: int
    offset: int


class EnforcementPlanDetailResponse(BaseModel):
    run: EnforcementPlanRunResponse
    units: list[EnforcementPlanUnitResponse]
    top_items: list[EnforcementPlanItemResponse]


class EnforcementPlanSummaryResponse(BaseModel):
    run: EnforcementPlanRunResponse | None = None
    priority_summary: dict[str, int] = Field(default_factory=dict)
    station_summary: dict[str, int] = Field(default_factory=dict)
    time_window_summary: dict[str, int] = Field(default_factory=dict)
    hotspot_type_summary: dict[str, int] = Field(default_factory=dict)
    predicted_records_covered: float = 0
    average_eps: float = 0
    average_confidence: float = 0


class EnforcementPlanGeoJsonResponse(BaseModel):
    type: str
    features: list[dict[str, Any]]
