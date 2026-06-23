from __future__ import annotations

from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class GeneratePredictionsRequest(BaseModel):
    prediction_date: date | None = None
    horizon_days: int = 1
    force: bool = True
    run_backtest: bool = True


class PredictionRunResponse(BaseModel):
    id: UUID
    dataset_id: UUID
    run_type: str
    model_name: str
    model_version: str
    prediction_date: date
    horizon_days: int
    status: str
    message: str | None = None
    error_message: str | None = None
    spatial_hotspots_count: int
    eligible_hotspots_count: int
    feature_rows_count: int
    predictions_count: int
    low_risk_count: int
    moderate_risk_count: int
    high_risk_count: int
    critical_risk_count: int
    avg_pics_f_score: float
    avg_confidence_score: float
    train_start_date: date | None = None
    train_end_date: date | None = None
    validation_start_date: date | None = None
    validation_end_date: date | None = None
    metrics_json: dict[str, Any] | None = None
    config_json: dict[str, Any] | None = None
    started_at: datetime
    completed_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PredictionRunListResponse(BaseModel):
    items: list[PredictionRunResponse]
    total: int
    limit: int
    offset: int


class GeneratePredictionsResponse(BaseModel):
    run_id: UUID
    dataset_id: UUID
    status: str
    prediction_date: date
    horizon_days: int
    eligible_hotspots_count: int
    feature_rows_count: int
    predictions_count: int
    low_risk_count: int
    moderate_risk_count: int
    high_risk_count: int
    critical_risk_count: int
    avg_pics_f_score: float
    avg_confidence_score: float
    message: str


class PeakWindowPrediction(BaseModel):
    window: str
    label: str
    probability: float


class ScoreBreakdown(BaseModel):
    forecast_volume_score: float = 0
    baseline_risk_component: float = 0
    trend_component: float = 0
    peak_window_component: float = 0
    obstruction_component: float = 0
    severity_component: float = 0
    hidden_visibility_component: float = 0
    evidence_component: float = 0


class ConfidenceBreakdown(BaseModel):
    history_depth_score: float = 0
    recent_activity_score: float = 0
    active_days_score: float = 0
    evidence_score: float = 0
    stability_score: float = 0


class ExplanationResponse(BaseModel):
    top_factors: list[str] = []
    risk_drivers: dict[str, str] = {}
    limitations: list[str] = []
    summary: str = ""


class PredictionListItem(BaseModel):
    id: UUID
    run_id: UUID
    dataset_id: UUID
    spatial_hotspot_id: UUID
    prediction_date: date
    hotspot_type: str
    hotspot_key: str
    display_name: str
    police_station: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    baseline_risk_score: float
    baseline_risk_level: str | None = None
    predicted_record_count: float
    predicted_risk_score: float
    pics_f_score: float
    predicted_risk_level: str
    confidence_score: float
    confidence_label: str
    predicted_peak_windows: list[dict[str, Any]] | None = None
    top_peak_window: str | None = None
    top_peak_window_label: str | None = None
    top_peak_window_probability: float
    recommendation_text: str | None = None
    rank_overall: int | None = None
    rank_within_type: int | None = None
    rank_within_police_station: int | None = None

    model_config = ConfigDict(from_attributes=True)


class PredictionDetailResponse(PredictionListItem):
    horizon_days: int
    score_breakdown: dict[str, Any] | None = None
    confidence_breakdown: dict[str, Any] | None = None
    explanation_json: dict[str, Any] | None = None
    explanation_text: str | None = None
    created_at: datetime


class PredictionListResponse(BaseModel):
    items: list[PredictionListItem]
    total: int
    limit: int
    offset: int


class BacktestMetricsResponse(BaseModel):
    id: UUID | None = None
    run_id: UUID | None = None
    evaluation_start_date: date | None = None
    evaluation_end_date: date | None = None
    validation_days: int = 0
    mae: float | None = None
    rmse: float | None = None
    median_absolute_error: float | None = None
    mean_absolute_percentage_error: float | None = None
    precision_at_10: float | None = None
    precision_at_25: float | None = None
    precision_at_50: float | None = None
    recall_at_25: float | None = None
    high_risk_precision: float | None = None
    high_risk_recall: float | None = None
    metrics_json: dict[str, Any] | None = None

    model_config = ConfigDict(from_attributes=True)


class PredictionSummaryResponse(BaseModel):
    run: PredictionRunResponse | None = None
    high_risk_count: int = 0
    critical_risk_count: int = 0
    top_prediction: PredictionListItem | None = None
    top_hidden_bottleneck: PredictionListItem | None = None
    average_confidence: float = 0
    backtest: BacktestMetricsResponse | None = None


class PredictionGeoJsonResponse(BaseModel):
    type: str
    features: list[dict[str, Any]]
