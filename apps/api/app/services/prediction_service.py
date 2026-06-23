from __future__ import annotations

from collections import defaultdict
from datetime import date
from statistics import median
import uuid
from typing import Any
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import ensure_database_available
from app.models.hotspot_daily_feature import HotspotDailyFeature
from app.models.hotspot_prediction import HotspotPrediction
from app.models.prediction_backtest import PredictionBacktest
from app.models.prediction_run import PredictionRun
from app.models.spatial_hotspot import SpatialHotspot
from app.schemas.predictions import (
    BacktestMetricsResponse,
    GeneratePredictionsRequest,
    GeneratePredictionsResponse,
    PredictionDetailResponse,
    PredictionListItem,
    PredictionListResponse,
    PredictionRunListResponse,
    PredictionRunResponse,
    PredictionSummaryResponse,
)
from app.services.forecasting_service import forecast_record_count
from app.services.peak_window_service import predict_peak_windows
from app.services.pics_f_service import calculate_pics_f
from app.services.prediction_backtest_service import run_backtest
from app.services.prediction_confidence_service import calculate_prediction_confidence
from app.services.prediction_explanation_service import build_prediction_explanation
from app.services.prediction_feature_service import (
    build_hotspot_daily_features,
    eligible_hotspots,
    target_feature_from_history,
)
from app.services.prediction_readiness_service import check_prediction_readiness
from app.services.prediction_recommendation_service import build_recommendation
from app.services.map_layer_service import _normalized_risk_levels

RUN_TYPE = "next_operational_day"
MODEL_NAME = "hybrid_explainable_forecast"
MODEL_VERSION = "v1"


def generate_predictions(db: Session, dataset_id: UUID, request: GeneratePredictionsRequest) -> GeneratePredictionsResponse:
    readiness = check_prediction_readiness(db, dataset_id, request.prediction_date)
    prediction_date = readiness.prediction_date
    _mark_stale_running_runs(db, dataset_id, prediction_date)
    existing = _existing_completed_run(db, dataset_id, prediction_date)
    if existing and not request.force:
        return _generate_response(existing, "Existing completed prediction run reused.")
    if request.force:
        _delete_previous_outputs(db, dataset_id, prediction_date)

    run = PredictionRun(
        dataset_id=dataset_id,
        run_type=RUN_TYPE,
        model_name=MODEL_NAME,
        model_version=MODEL_VERSION,
        prediction_date=prediction_date,
        horizon_days=request.horizon_days,
        status="running",
        message="Prediction generation started.",
        spatial_hotspots_count=readiness.spatial_hotspots_count,
        eligible_hotspots_count=readiness.eligible_hotspots_count,
        train_start_date=readiness.date_min,
        train_end_date=readiness.date_max,
        config_json={
            "model_name": MODEL_NAME,
            "model_version": MODEL_VERSION,
            "date_logic": "prediction_date = dataset max created_date + 1 day when omitted",
        },
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    try:
        feature_count = build_hotspot_daily_features(db, dataset_id, readiness.date_min, readiness.date_max, force=request.force)
        hotspots = eligible_hotspots(db, dataset_id)
        features_by_hotspot = _features_by_hotspot(db, dataset_id)
        candidates = _build_prediction_candidates(
            hotspots=hotspots,
            features_by_hotspot=features_by_hotspot,
            date_min=readiness.date_min,
            date_max=readiness.date_max,
            prediction_date=prediction_date,
            horizon_days=request.horizon_days,
        )
        _rank_candidates(candidates)
        _insert_predictions(db, run, candidates)
        _update_run_summary(run, candidates, feature_count)
        if request.run_backtest:
            backtest = run_backtest(
                db,
                run,
                hotspots,
                features_by_hotspot,
                readiness.date_min,
                readiness.date_max,
            )
            if backtest:
                db.flush()
                run.validation_start_date = backtest.evaluation_start_date
                run.validation_end_date = backtest.evaluation_end_date
                run.metrics_json = {"backtest_id": str(backtest.id) if backtest.id else None}
        run.status = "completed"
        run.message = "Prediction intelligence generated successfully"
        run.completed_at = func.now()
        db.commit()
        db.refresh(run)
        return _generate_response(run, "Prediction intelligence generated successfully")
    except Exception as exc:
        db.rollback()
        failed_run = db.get(PredictionRun, run.id)
        if failed_run:
            failed_run.status = "failed"
            failed_run.error_message = str(exc)
            failed_run.completed_at = func.now()
            db.commit()
        raise


def latest_completed_run(db: Session, run_id: UUID | None = None, dataset_id: UUID | None = None) -> PredictionRun | None:
    ensure_database_available(db)
    if run_id:
        return db.query(PredictionRun).filter(PredictionRun.id == run_id, PredictionRun.status == "completed").one_or_none()
    query = db.query(PredictionRun).filter(PredictionRun.status == "completed")
    if dataset_id:
        query = query.filter(PredictionRun.dataset_id == dataset_id)
    return query.order_by(PredictionRun.completed_at.desc().nullslast(), PredictionRun.created_at.desc()).first()


def list_prediction_runs(
    db: Session,
    dataset_id: UUID | None = None,
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> PredictionRunListResponse:
    ensure_database_available(db)
    query = db.query(PredictionRun)
    if dataset_id:
        query = query.filter(PredictionRun.dataset_id == dataset_id)
    if status:
        query = query.filter(PredictionRun.status == status)
    total = query.count()
    rows = query.order_by(PredictionRun.created_at.desc()).offset(offset).limit(limit).all()
    return PredictionRunListResponse(
        items=[PredictionRunResponse.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


def get_prediction_run(db: Session, run_id: UUID) -> PredictionRunResponse:
    run = db.get(PredictionRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Prediction run not found.")
    return PredictionRunResponse.model_validate(run)


def prediction_summary(db: Session, run_id: UUID | None = None, dataset_id: UUID | None = None) -> PredictionSummaryResponse:
    run = latest_completed_run(db, run_id=run_id, dataset_id=dataset_id)
    if run is None:
        return PredictionSummaryResponse()
    top_prediction = (
        db.query(HotspotPrediction)
        .filter(HotspotPrediction.run_id == run.id)
        .order_by(HotspotPrediction.rank_overall.asc())
        .first()
    )
    top_hidden = (
        db.query(HotspotPrediction)
        .filter(HotspotPrediction.run_id == run.id, HotspotPrediction.hotspot_type == "hidden_grid")
        .order_by(HotspotPrediction.rank_within_type.asc())
        .first()
    )
    backtest = db.query(PredictionBacktest).filter(PredictionBacktest.run_id == run.id).order_by(PredictionBacktest.created_at.desc()).first()
    return PredictionSummaryResponse(
        run=PredictionRunResponse.model_validate(run),
        high_risk_count=run.high_risk_count,
        critical_risk_count=run.critical_risk_count,
        top_prediction=PredictionListItem.model_validate(top_prediction) if top_prediction else None,
        top_hidden_bottleneck=PredictionListItem.model_validate(top_hidden) if top_hidden else None,
        average_confidence=run.avg_confidence_score,
        backtest=BacktestMetricsResponse.model_validate(backtest) if backtest else None,
    )


def list_predictions(
    db: Session,
    run_id: UUID | None = None,
    dataset_id: UUID | None = None,
    hotspot_type: str | None = None,
    risk_level: str | None = None,
    risk_levels: str | None = None,
    confidence_label: str | None = None,
    police_station: str | None = None,
    limit: int = 50,
    offset: int = 0,
    sort_by: str = "rank_overall",
    sort_order: str = "asc",
) -> PredictionListResponse:
    run = latest_completed_run(db, run_id=run_id, dataset_id=dataset_id)
    if run is None:
        return PredictionListResponse(items=[], total=0, limit=limit, offset=offset)
    query = db.query(HotspotPrediction).filter(HotspotPrediction.run_id == run.id)
    if hotspot_type:
        query = query.filter(HotspotPrediction.hotspot_type == hotspot_type)
    selected_levels = _normalized_risk_levels(risk_levels=risk_levels, risk_level=risk_level)
    if selected_levels:
        query = query.filter(HotspotPrediction.predicted_risk_level.in_(selected_levels))
    if confidence_label:
        query = query.filter(HotspotPrediction.confidence_label == confidence_label)
    if police_station:
        query = query.filter(HotspotPrediction.police_station == police_station)
    total = query.count()
    sort_columns = {
        "pics_f_score": HotspotPrediction.pics_f_score,
        "predicted_record_count": HotspotPrediction.predicted_record_count,
        "confidence_score": HotspotPrediction.confidence_score,
        "rank_overall": HotspotPrediction.rank_overall,
    }
    sort_column = sort_columns.get(sort_by, HotspotPrediction.rank_overall)
    query = query.order_by(sort_column.desc() if sort_order == "desc" else sort_column.asc(), HotspotPrediction.id.asc())
    rows = query.offset(offset).limit(limit).all()
    return PredictionListResponse(
        items=[PredictionListItem.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


def get_prediction_detail(db: Session, prediction_id: UUID) -> PredictionDetailResponse:
    prediction = db.get(HotspotPrediction, prediction_id)
    if prediction is None:
        raise HTTPException(status_code=404, detail="Prediction not found.")
    return PredictionDetailResponse.model_validate(prediction)


def _existing_completed_run(db: Session, dataset_id: UUID, prediction_date: date) -> PredictionRun | None:
    return (
        db.query(PredictionRun)
        .filter(
            PredictionRun.dataset_id == dataset_id,
            PredictionRun.prediction_date == prediction_date,
            PredictionRun.model_name == MODEL_NAME,
            PredictionRun.model_version == MODEL_VERSION,
            PredictionRun.status == "completed",
        )
        .order_by(PredictionRun.completed_at.desc().nullslast(), PredictionRun.created_at.desc())
        .first()
    )


def _delete_previous_outputs(db: Session, dataset_id: UUID, prediction_date: date) -> None:
    previous_runs = (
        db.query(PredictionRun)
        .filter(
            PredictionRun.dataset_id == dataset_id,
            PredictionRun.prediction_date == prediction_date,
            PredictionRun.model_name == MODEL_NAME,
            PredictionRun.model_version == MODEL_VERSION,
        )
        .all()
    )
    previous_run_ids = [run.id for run in previous_runs]
    if previous_run_ids:
        db.query(HotspotPrediction).filter(HotspotPrediction.run_id.in_(previous_run_ids)).delete(synchronize_session=False)
        db.query(PredictionBacktest).filter(PredictionBacktest.run_id.in_(previous_run_ids)).delete(synchronize_session=False)
        db.query(PredictionRun).filter(PredictionRun.id.in_(previous_run_ids)).delete(synchronize_session=False)
        db.commit()


def _mark_stale_running_runs(db: Session, dataset_id: UUID, prediction_date: date) -> None:
    stale_runs = (
        db.query(PredictionRun)
        .filter(
            PredictionRun.dataset_id == dataset_id,
            PredictionRun.prediction_date == prediction_date,
            PredictionRun.model_name == MODEL_NAME,
            PredictionRun.model_version == MODEL_VERSION,
            PredictionRun.status == "running",
        )
        .all()
    )
    for run in stale_runs:
        run.status = "failed"
        run.error_message = "Prediction generation was interrupted before completion."
        run.completed_at = func.now()
    if stale_runs:
        db.commit()


def _features_by_hotspot(db: Session, dataset_id: UUID) -> dict[UUID, list[dict[str, Any]]]:
    rows = db.execute(
        select(
            HotspotDailyFeature.spatial_hotspot_id,
            HotspotDailyFeature.feature_date,
            HotspotDailyFeature.observed_record_count,
            HotspotDailyFeature.avg_vehicle_obstruction,
            HotspotDailyFeature.avg_violation_severity,
            HotspotDailyFeature.avg_evidence_confidence,
            HotspotDailyFeature.multi_violation_share,
            HotspotDailyFeature.late_night_records,
            HotspotDailyFeature.early_morning_records,
            HotspotDailyFeature.morning_peak_records,
            HotspotDailyFeature.afternoon_records,
            HotspotDailyFeature.evening_records,
            HotspotDailyFeature.night_records,
        )
        .where(HotspotDailyFeature.dataset_id == dataset_id)
        .order_by(HotspotDailyFeature.spatial_hotspot_id.asc(), HotspotDailyFeature.feature_date.asc())
    ).mappings().all()
    grouped: dict[UUID, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["spatial_hotspot_id"]].append(dict(row))
    return grouped


def _build_prediction_candidates(
    hotspots: list[SpatialHotspot],
    features_by_hotspot: dict[UUID, list[HotspotDailyFeature]],
    date_min: date,
    date_max: date,
    prediction_date: date,
    horizon_days: int,
) -> list[dict[str, Any]]:
    total_dataset_days = (date_max - date_min).days + 1
    candidates = []
    for hotspot in hotspots:
        history = features_by_hotspot.get(hotspot.id, [])
        target_feature = target_feature_from_history(hotspot, history, prediction_date)
        predicted_count, forecast_inputs = forecast_record_count(target_feature, hotspot)
        peak_windows = predict_peak_windows(target_feature, hotspot)
        candidates.append(
            {
                "hotspot": hotspot,
                "feature": target_feature,
                "prediction_date": prediction_date,
                "horizon_days": horizon_days,
                "predicted_record_count": predicted_count,
                "peak_windows": peak_windows,
                "forecast_inputs": forecast_inputs,
                "total_dataset_days": total_dataset_days,
            }
        )
    counts_by_type: dict[str, list[float]] = defaultdict(list)
    for candidate in candidates:
        counts_by_type[candidate["hotspot"].hotspot_type].append(candidate["predicted_record_count"])
    medians_by_type = {key: median(values) if values else 0 for key, values in counts_by_type.items()}
    for candidate in candidates:
        hotspot = candidate["hotspot"]
        same_type_counts = counts_by_type[hotspot.hotspot_type]
        pics_f, risk_level, score_breakdown = calculate_pics_f(
            candidate["feature"],
            hotspot,
            candidate["predicted_record_count"],
            same_type_counts,
            candidate["peak_windows"],
        )
        confidence, confidence_label, confidence_breakdown, confidence_reasons = calculate_prediction_confidence(
            candidate["feature"],
            hotspot,
            date_min,
            prediction_date,
            candidate["total_dataset_days"],
        )
        explanation_json, explanation_text = build_prediction_explanation(
            candidate["feature"],
            hotspot,
            risk_level,
            candidate["predicted_record_count"],
            score_breakdown,
            confidence,
            confidence_reasons,
            candidate["peak_windows"],
            float(medians_by_type.get(hotspot.hotspot_type) or 0),
        )
        top_peak = candidate["peak_windows"][0] if candidate["peak_windows"] else {}
        score_breakdown = {**score_breakdown, "forecast_inputs": candidate["forecast_inputs"]}
        recommendation = build_recommendation(hotspot, risk_level, top_peak.get("label"))
        candidate.update(
            {
                "pics_f_score": pics_f,
                "predicted_risk_score": pics_f,
                "predicted_risk_level": risk_level,
                "confidence_score": confidence,
                "confidence_label": confidence_label,
                "score_breakdown": score_breakdown,
                "confidence_breakdown": confidence_breakdown,
                "explanation_json": explanation_json,
                "explanation_text": explanation_text,
                "recommendation_text": recommendation,
                "top_peak_window": top_peak.get("window"),
                "top_peak_window_label": top_peak.get("label"),
                "top_peak_window_probability": float(top_peak.get("probability") or 0),
            }
        )
    return candidates


def _rank_candidates(candidates: list[dict[str, Any]]) -> None:
    ordered = sorted(
        candidates,
        key=lambda candidate: (
            -candidate["pics_f_score"],
            -candidate["predicted_record_count"],
            -candidate["confidence_score"],
            candidate["hotspot"].display_name,
            str(candidate["hotspot"].id),
        ),
    )
    type_counts: dict[str, int] = defaultdict(int)
    station_counts: dict[str, int] = defaultdict(int)
    for index, candidate in enumerate(ordered, start=1):
        hotspot = candidate["hotspot"]
        type_counts[hotspot.hotspot_type] += 1
        station_key = hotspot.police_station or "unknown"
        station_counts[station_key] += 1
        candidate["rank_overall"] = index
        candidate["rank_within_type"] = type_counts[hotspot.hotspot_type]
        candidate["rank_within_police_station"] = station_counts[station_key]


def _insert_predictions(db: Session, run: PredictionRun, candidates: list[dict[str, Any]]) -> None:
    rows = []
    for candidate in candidates:
        hotspot = candidate["hotspot"]
        rows.append(
            {
                "id": uuid.uuid4(),
                "run_id": run.id,
                "dataset_id": run.dataset_id,
                "spatial_hotspot_id": hotspot.id,
                "prediction_date": candidate["prediction_date"],
                "horizon_days": candidate["horizon_days"],
                "hotspot_type": hotspot.hotspot_type,
                "hotspot_key": hotspot.hotspot_key,
                "display_name": hotspot.display_name,
                "police_station": hotspot.police_station,
                "latitude": hotspot.latitude,
                "longitude": hotspot.longitude,
                "baseline_risk_score": hotspot.baseline_risk_score,
                "baseline_risk_level": hotspot.risk_level,
                "predicted_record_count": candidate["predicted_record_count"],
                "predicted_risk_score": candidate["predicted_risk_score"],
                "pics_f_score": candidate["pics_f_score"],
                "predicted_risk_level": candidate["predicted_risk_level"],
                "confidence_score": candidate["confidence_score"],
                "confidence_label": candidate["confidence_label"],
                "predicted_peak_windows": candidate["peak_windows"],
                "top_peak_window": candidate["top_peak_window"],
                "top_peak_window_label": candidate["top_peak_window_label"],
                "top_peak_window_probability": candidate["top_peak_window_probability"],
                "score_breakdown": candidate["score_breakdown"],
                "confidence_breakdown": candidate["confidence_breakdown"],
                "explanation_json": candidate["explanation_json"],
                "explanation_text": candidate["explanation_text"],
                "recommendation_text": candidate["recommendation_text"],
                "rank_overall": candidate["rank_overall"],
                "rank_within_type": candidate["rank_within_type"],
                "rank_within_police_station": candidate["rank_within_police_station"],
            }
        )
    if rows:
        db.bulk_insert_mappings(HotspotPrediction, rows)


def _update_run_summary(run: PredictionRun, candidates: list[dict[str, Any]], feature_count: int) -> None:
    risk_counts = defaultdict(int)
    for candidate in candidates:
        risk_counts[candidate["predicted_risk_level"]] += 1
    run.feature_rows_count = feature_count
    run.predictions_count = len(candidates)
    run.low_risk_count = risk_counts["low"]
    run.moderate_risk_count = risk_counts["moderate"]
    run.high_risk_count = risk_counts["high"]
    run.critical_risk_count = risk_counts["critical"]
    run.avg_pics_f_score = round(sum(candidate["pics_f_score"] for candidate in candidates) / len(candidates), 4) if candidates else 0
    run.avg_confidence_score = round(sum(candidate["confidence_score"] for candidate in candidates) / len(candidates), 4) if candidates else 0


def _generate_response(run: PredictionRun, message: str) -> GeneratePredictionsResponse:
    return GeneratePredictionsResponse(
        run_id=run.id,
        dataset_id=run.dataset_id,
        status=run.status,
        prediction_date=run.prediction_date,
        horizon_days=run.horizon_days,
        eligible_hotspots_count=run.eligible_hotspots_count,
        feature_rows_count=run.feature_rows_count,
        predictions_count=run.predictions_count,
        low_risk_count=run.low_risk_count,
        moderate_risk_count=run.moderate_risk_count,
        high_risk_count=run.high_risk_count,
        critical_risk_count=run.critical_risk_count,
        avg_pics_f_score=run.avg_pics_f_score,
        avg_confidence_score=run.avg_confidence_score,
        message=message,
    )
