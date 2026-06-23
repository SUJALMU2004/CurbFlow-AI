from __future__ import annotations

from datetime import date, timedelta
import uuid

from sqlalchemy.orm import Session

from app.models.prediction_backtest import PredictionBacktest
from app.models.prediction_run import PredictionRun
from app.models.spatial_hotspot import SpatialHotspot
from app.services.forecasting_service import forecast_record_count
from app.services.prediction_feature_service import target_feature_from_history
from app.utils.prediction_math import mean, median_absolute, rmse, safe_divide


def run_backtest(
    db: Session,
    run: PredictionRun,
    hotspots: list[SpatialHotspot],
    features_by_hotspot: dict[uuid.UUID, list[dict]],
    date_min: date,
    date_max: date,
    validation_days: int = 21,
) -> PredictionBacktest | None:
    if date_max <= date_min:
        return None
    evaluation_start = max(date_min + timedelta(days=28), date_max - timedelta(days=validation_days - 1))
    evaluation_dates = [evaluation_start + timedelta(days=index) for index in range((date_max - evaluation_start).days + 1)]
    errors: list[float] = []
    percentage_errors: list[float] = []
    precision_10: list[float] = []
    precision_25: list[float] = []
    precision_50: list[float] = []
    recall_25: list[float] = []
    high_precision: list[float] = []
    high_recall: list[float] = []
    for validation_date in evaluation_dates:
        daily_scores = []
        for hotspot in hotspots:
            history = features_by_hotspot.get(hotspot.id, [])
            if not any(row["feature_date"] < validation_date for row in history):
                continue
            target_feature = target_feature_from_history(hotspot, history, validation_date)
            predicted_count, _ = forecast_record_count(target_feature, hotspot)
            actual_row = next((row for row in history if row["feature_date"] == validation_date), None)
            actual_count = float(actual_row["observed_record_count"] if actual_row else 0)
            actual_pressure = actual_count
            if actual_row:
                actual_pressure *= 1 + safe_divide(actual_row["avg_vehicle_obstruction"], 4.5)
                actual_pressure *= 1 + safe_divide(actual_row["avg_violation_severity"], 2.8)
            errors.append(predicted_count - actual_count)
            if actual_count > 0:
                percentage_errors.append(abs(predicted_count - actual_count) / actual_count)
            daily_scores.append(
                {
                    "id": hotspot.id,
                    "predicted": predicted_count,
                    "actual_pressure": actual_pressure,
                }
            )
        if daily_scores:
            precision_10.append(_precision_at_k(daily_scores, 10))
            precision_25.append(_precision_at_k(daily_scores, 25))
            precision_50.append(_precision_at_k(daily_scores, 50))
            recall_25.append(_recall_at_k(daily_scores, 25))
            hp, hr = _high_risk_metrics(daily_scores)
            high_precision.append(hp)
            high_recall.append(hr)
    abs_errors = [abs(error) for error in errors]
    backtest = PredictionBacktest(
        run_id=run.id,
        dataset_id=run.dataset_id,
        model_name=run.model_name,
        model_version=run.model_version,
        evaluation_start_date=evaluation_start,
        evaluation_end_date=date_max,
        validation_days=len(evaluation_dates),
        mae=round(mean(abs_errors), 4),
        rmse=round(rmse(errors), 4),
        median_absolute_error=round(median_absolute(errors), 4),
        mean_absolute_percentage_error=round(mean(percentage_errors), 4),
        precision_at_10=round(mean(precision_10), 4),
        precision_at_25=round(mean(precision_25), 4),
        precision_at_50=round(mean(precision_50), 4),
        recall_at_25=round(mean(recall_25), 4),
        high_risk_precision=round(mean(high_precision), 4),
        high_risk_recall=round(mean(high_recall), 4),
        actual_top_k_definition="observed_record_count * (1 + avg_vehicle_obstruction / 4.5) * (1 + avg_violation_severity / 2.8)",
        metrics_json={"validation_dates": [item.isoformat() for item in evaluation_dates]},
    )
    db.add(backtest)
    return backtest


def _precision_at_k(rows: list[dict], k: int) -> float:
    if not rows:
        return 0.0
    predicted_top = {row["id"] for row in sorted(rows, key=lambda row: (-row["predicted"], str(row["id"])))[:k]}
    actual_top = {row["id"] for row in sorted(rows, key=lambda row: (-row["actual_pressure"], str(row["id"])))[:k]}
    return safe_divide(len(predicted_top & actual_top), min(k, len(predicted_top)))


def _recall_at_k(rows: list[dict], k: int) -> float:
    if not rows:
        return 0.0
    predicted_top = {row["id"] for row in sorted(rows, key=lambda row: (-row["predicted"], str(row["id"])))[:k]}
    actual_top = {row["id"] for row in sorted(rows, key=lambda row: (-row["actual_pressure"], str(row["id"])))[:k]}
    return safe_divide(len(predicted_top & actual_top), len(actual_top))


def _high_risk_metrics(rows: list[dict]) -> tuple[float, float]:
    if not rows:
        return 0.0, 0.0
    k = max(1, int(len(rows) * 0.25))
    predicted_high = {row["id"] for row in sorted(rows, key=lambda row: (-row["predicted"], str(row["id"])))[:k]}
    actual_high = {row["id"] for row in sorted(rows, key=lambda row: (-row["actual_pressure"], str(row["id"])))[:k]}
    return safe_divide(len(predicted_high & actual_high), len(predicted_high)), safe_divide(len(predicted_high & actual_high), len(actual_high))
