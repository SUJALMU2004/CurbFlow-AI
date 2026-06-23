from __future__ import annotations

from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class ReportContextIds(BaseModel):
    dataset_id: UUID | None = None
    prediction_run_id: UUID | None = None
    plan_run_id: UUID | None = None
    selection_reason: str | None = None


class ReportDatasetOption(BaseModel):
    id: UUID
    name: str
    status: str


class ReportPredictionRunOption(BaseModel):
    id: UUID
    dataset_id: UUID
    prediction_date: date
    status: str
    predictions_count: int
    created_at: datetime
    completed_at: datetime | None = None


class ReportPlanRunOption(BaseModel):
    id: UUID
    short_id: str
    planning_mode: str
    plan_date: date
    status: str
    total_selected_items: int
    planning_units_created: int
    top_police_station: str | None = None
    top_time_window_label: str | None = None
    created_at: datetime
    completed_at: datetime | None = None
    is_global_default_plan: bool
    is_balanced_plan: bool
    is_custom_plan: bool
    is_recommended_default: bool
    selection_reason: str | None = None


class ReportContextResponse(BaseModel):
    recommended_default_context: ReportContextIds
    latest_dataset: ReportDatasetOption | None = None
    latest_completed_prediction_run: ReportPredictionRunOption | None = None
    latest_completed_global_default_plan: ReportPlanRunOption | None = None
    latest_completed_balanced_plan: ReportPlanRunOption | None = None
    latest_completed_plan: ReportPlanRunOption | None = None
    available_prediction_runs: list[ReportPredictionRunOption] = Field(default_factory=list)
    available_plan_runs: list[ReportPlanRunOption] = Field(default_factory=list)


class ReportReadinessResponse(BaseModel):
    dataset_ready: bool
    spatial_ready: bool
    prediction_ready: bool
    plan_ready: bool
    report_ready: bool
    missing_requirements: list[str] = Field(default_factory=list)
    recommended_context: ReportContextIds


class ReportMetadata(BaseModel):
    report_title: str
    report_subtitle: str
    generated_at: datetime
    dataset_id: UUID | None = None
    dataset_name: str | None = None
    dataset_status: str | None = None
    prediction_run_id: UUID | None = None
    plan_run_id: UUID | None = None
    plan_date: date | None = None
    prediction_date: date | None = None
    planning_mode: str | None = None
    planner_version: str | None = None
    config_hash_short: str | None = None
    plan_short_id: str | None = None
    prediction_run_short_id: str | None = None
    dataset_short_id: str | None = None
    report_context_reason: str | None = None
    is_global_default_plan: bool = False
    is_custom_plan: bool = False


class ExecutiveSummary(BaseModel):
    headline: str
    summary_text: str
    key_findings: list[str] = Field(default_factory=list)
    operational_takeaway: str


class DatasetSummary(BaseModel):
    dataset_id: UUID | None = None
    dataset_name: str | None = None
    status: str | None = None
    uploaded_at: datetime | None = None
    processed_at: datetime | None = None
    date_start: date | None = None
    date_end: date | None = None
    raw_rows: int | None = None
    cleaned_rows: int | None = None
    exploded_violation_rows: int | None = None
    valid_coordinate_rows: int | None = None
    duplicate_records_flagged: int | None = None
    quality_issue_count: int | None = None
    police_station_count: int | None = None
    vehicle_type_count: int | None = None
    violation_type_count: int | None = None


class QualityIssueBreakdownItem(BaseModel):
    issue_type: str
    count: int
    severity: str | None = None


class DataQualitySummary(BaseModel):
    total_quality_issues: int | None = None
    duplicate_records: int | None = None
    invalid_coordinates: int | None = None
    unknown_vehicle_types: int | None = None
    missing_police_station: int | None = None
    missing_junction_name: int | None = None
    quality_issue_breakdown: list[QualityIssueBreakdownItem] = Field(default_factory=list)
    quality_notes: list[str] = Field(default_factory=list)


class TopSpatialItem(BaseModel):
    display_name: str
    hotspot_type: str
    risk_score: float
    risk_level: str
    record_count: int
    police_station: str | None = None
    latitude: float | None = None
    longitude: float | None = None


class SpatialSummary(BaseModel):
    junction_hotspots: int = 0
    hidden_bottlenecks: int = 0
    corridors: int = 0
    high_junction_hotspots: int = 0
    high_hidden_bottlenecks: int = 0
    high_corridors: int = 0
    critical_junction_hotspots: int = 0
    critical_hidden_bottlenecks: int = 0
    top_junction_hotspots: list[TopSpatialItem] = Field(default_factory=list)
    top_hidden_bottlenecks: list[TopSpatialItem] = Field(default_factory=list)
    spatial_method_note: str


class PredictionTopItem(BaseModel):
    display_name: str
    hotspot_type: str
    predicted_risk_level: str
    pics_f_score: float
    confidence_score: float
    predicted_record_count: float
    police_station: str | None = None
    recommended_time_window_label: str | None = None


class PredictionSummaryReport(BaseModel):
    prediction_run_id: UUID | None = None
    prediction_date: date | None = None
    status: str | None = None
    total_predictions: int | None = None
    risk_counts: dict[str, int] = Field(default_factory=dict)
    low_count: int = 0
    moderate_count: int = 0
    high_count: int = 0
    critical_count: int = 0
    average_pics_f: float | None = None
    average_confidence: float | None = None
    top_prediction: PredictionTopItem | None = None
    top_hidden_prediction: PredictionTopItem | None = None
    backtest_metrics: dict[str, Any] | None = None
    prediction_method_note: str


class EnforcementSummaryReport(BaseModel):
    plan_run_id: UUID
    plan_date: date
    planning_mode: str
    planner_version: str
    config_hash_short: str
    status: str
    selected_items: int
    planning_units: int
    hidden_grid_items: int
    junction_items: int
    priority_counts: dict[str, int]
    average_eps: float
    average_pics_f: float
    average_confidence: float
    predicted_records_covered: float
    top_station: str | None = None
    top_time_window: str | None = None
    capacity_note: str
    is_global_default_plan: bool
    is_custom_plan: bool


class ReportPlanningUnit(BaseModel):
    id: UUID
    unit_number: int
    unit_label: str
    police_station: str
    recommended_time_window: str
    recommended_time_window_label: str
    item_count: int
    hidden_grid_items: int
    junction_items: int
    average_eps: float
    average_pics_f: float
    average_confidence: float
    predicted_records_covered: float
    top_zone_names: list[str]
    unit_consistency: str


class ReportPriorityItem(BaseModel):
    id: UUID
    rank_overall: int | None = None
    unit_number: int | None = None
    unit_label: str | None = None
    rank_within_unit: int | None = None
    sequence_order: int | None = None
    display_name: str
    hotspot_type: str
    is_hidden_bottleneck: bool
    police_station: str
    recommended_time_window: str
    recommended_time_window_label: str
    priority_level: str
    eps_score: float
    pics_f_score: float
    confidence_score: float
    predicted_record_count: float
    action_type: str
    action_label: str
    recommendation_text: str | None = None
    reason_text: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    prediction_id: UUID
    spatial_hotspot_id: UUID
    plan_item_id: UUID


class HiddenBottleneckReportSummary(BaseModel):
    selected_hidden_bottlenecks: int = 0
    selected_hidden_share: float = 0
    top_hidden_items: list[ReportPriorityItem] = Field(default_factory=list)
    why_hidden_bottlenecks_matter: str


class MethodologySection(BaseModel):
    title: str
    description: str
    inputs: list[str]
    outputs: list[str]


class ReportDataLineage(BaseModel):
    dataset_id: UUID | None = None
    prediction_run_id: UUID | None = None
    plan_run_id: UUID | None = None
    source_tables: list[str] = Field(default_factory=list)
    privacy_note: str


class EvaluationReportResponse(BaseModel):
    report_metadata: ReportMetadata
    executive_summary: ExecutiveSummary
    dataset_summary: DatasetSummary
    data_quality_summary: DataQualitySummary
    spatial_summary: SpatialSummary
    prediction_summary: PredictionSummaryReport
    enforcement_summary: EnforcementSummaryReport | None = None
    planning_units: list[ReportPlanningUnit] = Field(default_factory=list)
    top_priority_items: list[ReportPriorityItem] = Field(default_factory=list)
    hidden_bottleneck_summary: HiddenBottleneckReportSummary
    methodology: list[MethodologySection] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)
    data_lineage: ReportDataLineage
    readiness: ReportReadinessResponse
