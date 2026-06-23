from datetime import date

from app.models.spatial_hotspot import SpatialHotspot
from app.services.forecasting_service import forecast_record_count
from app.services.peak_window_service import predict_peak_windows
from app.services.pics_f_service import calculate_pics_f
from app.services.prediction_confidence_service import calculate_prediction_confidence
from app.services.prediction_explanation_service import build_prediction_explanation
from app.services.prediction_feature_service import target_feature_from_history
from app.services.prediction_recommendation_service import build_recommendation
from app.utils.prediction_math import clamp, confidence_label_from_score, percentile_rank, risk_level_from_pics_f, safe_divide


def test_prediction_math_helpers() -> None:
    assert clamp(5, 0, 3) == 3
    assert safe_divide(4, 0) == 0
    assert percentile_rank(20, [10, 20, 30]) == 0.5
    assert risk_level_from_pics_f(61) == "high"
    assert confidence_label_from_score(71) == "high"


def test_target_feature_uses_only_history_before_target_date() -> None:
    hotspot = SpatialHotspot(
        dataset_id="00000000-0000-0000-0000-000000000001",
        id="00000000-0000-0000-0000-000000000002",
        hotspot_type="junction",
        hotspot_key="junction:test:test",
        display_name="Test Junction",
        active_days=2,
        total_records=12,
    )
    history = [
        {
            "feature_date": date(2024, 1, 1),
            "observed_record_count": 3,
            "avg_vehicle_obstruction": 2,
            "avg_violation_severity": 1.5,
            "avg_evidence_confidence": 0.8,
            "multi_violation_share": 0.2,
            "late_night_records": 0,
            "early_morning_records": 0,
            "morning_peak_records": 3,
            "afternoon_records": 0,
            "evening_records": 0,
            "night_records": 0,
        },
        {
            "feature_date": date(2024, 1, 2),
            "observed_record_count": 99,
            "avg_vehicle_obstruction": 4,
            "avg_violation_severity": 2,
            "avg_evidence_confidence": 0.9,
            "multi_violation_share": 0.3,
            "late_night_records": 0,
            "early_morning_records": 0,
            "morning_peak_records": 0,
            "afternoon_records": 0,
            "evening_records": 99,
            "night_records": 0,
        },
    ]
    target = target_feature_from_history(hotspot, history, date(2024, 1, 2))
    assert target["records_prev_1d"] == 3
    assert target["records_prev_3d"] == 3
    assert target["evening_share_7d"] == 0


def test_forecast_peak_pics_confidence_and_text_services() -> None:
    hotspot = SpatialHotspot(
        hotspot_type="hidden_grid",
        hotspot_key="hidden_grid:test:12.000_77.000",
        display_name="Hidden Grid",
        active_days=45,
        total_records=100,
        records_per_active_day=2.5,
        baseline_risk_score=72,
        risk_level="high",
        avg_vehicle_obstruction=2.5,
        avg_violation_severity=1.8,
        avg_evidence_confidence=0.82,
        time_window_summary={"morning_peak": 20, "evening": 5},
    )
    feature = {
        "avg_records_7d": 3,
        "avg_records_14d": 2,
        "avg_records_28d": 1.5,
        "same_weekday_avg_4w": 2.5,
        "active_days_prev_7d": 5,
        "active_days_prev_14d": 9,
        "active_days_prev_28d": 18,
        "recent_trend_7_vs_28": 2,
        "avg_obstruction_28d": 2.8,
        "avg_severity_28d": 1.9,
        "avg_evidence_28d": 0.85,
        "morning_peak_share_7d": 0.6,
        "morning_peak_share_28d": 0.5,
        "evening_share_7d": 0.2,
        "evening_share_28d": 0.3,
        "all_time_window_shares": {"morning_peak": 0.55, "evening": 0.25},
    }
    predicted_count, forecast_inputs = forecast_record_count(feature, hotspot)
    assert predicted_count > 0
    assert forecast_inputs["sparse_multiplier"] == 1
    peaks = predict_peak_windows(feature, hotspot)
    assert peaks[0]["window"] == "morning_peak"
    pics_f, risk_level, score_breakdown = calculate_pics_f(feature, hotspot, predicted_count, [1, predicted_count, 8], peaks)
    assert pics_f > 0
    assert risk_level in {"low", "moderate", "high", "critical"}
    confidence, label, confidence_breakdown, reasons = calculate_prediction_confidence(feature, hotspot, date(2024, 1, 1), date(2024, 4, 1), 90)
    assert confidence > 0
    assert label in {"low", "medium", "high"}
    explanation, text = build_prediction_explanation(feature, hotspot, risk_level, predicted_count, score_breakdown, confidence, reasons, peaks, 1)
    assert "hidden_bottleneck" in explanation["top_factors"]
    assert "Predicted" in text
    assert "Priority" in build_recommendation(hotspot, risk_level, peaks[0]["label"])
