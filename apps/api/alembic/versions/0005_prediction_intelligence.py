"""Prediction intelligence tables.

Revision ID: 0005_prediction
Revises: 0004_cleanup_idx
Create Date: 2026-06-23
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0005_prediction"
down_revision: Union[str, None] = "0004_cleanup_idx"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "prediction_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("run_type", sa.Text(), nullable=False),
        sa.Column("model_name", sa.Text(), nullable=False),
        sa.Column("model_version", sa.Text(), nullable=False),
        sa.Column("prediction_date", sa.Date(), nullable=False),
        sa.Column("horizon_days", sa.Integer(), server_default="1", nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("spatial_hotspots_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("eligible_hotspots_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("feature_rows_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("predictions_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("low_risk_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("moderate_risk_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("high_risk_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("critical_risk_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("avg_pics_f_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("avg_confidence_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("train_start_date", sa.Date(), nullable=True),
        sa.Column("train_end_date", sa.Date(), nullable=True),
        sa.Column("validation_start_date", sa.Date(), nullable=True),
        sa.Column("validation_end_date", sa.Date(), nullable=True),
        sa.Column("metrics_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("config_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    for column in ("dataset_id", "prediction_date", "status", "model_name", "model_version", "created_at"):
        op.create_index(f"ix_prediction_runs_{column}", "prediction_runs", [column])

    op.create_table(
        "hotspot_daily_features",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("spatial_hotspot_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("feature_date", sa.Date(), nullable=False),
        sa.Column("hotspot_type", sa.Text(), nullable=False),
        sa.Column("hotspot_key", sa.Text(), nullable=False),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("police_station", sa.Text(), nullable=True),
        sa.Column("observed_record_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("observed_exploded_violation_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("avg_vehicle_obstruction", sa.Float(), server_default="0", nullable=False),
        sa.Column("avg_violation_severity", sa.Float(), server_default="0", nullable=False),
        sa.Column("avg_evidence_confidence", sa.Float(), server_default="0", nullable=False),
        sa.Column("avg_multi_violation_complexity", sa.Float(), server_default="0", nullable=False),
        sa.Column("multi_violation_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("multi_violation_share", sa.Float(), server_default="0", nullable=False),
        sa.Column("repeat_vehicle_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("repeat_vehicle_share", sa.Float(), server_default="0", nullable=False),
        sa.Column("unique_vehicle_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("late_night_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("early_morning_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("morning_peak_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("afternoon_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("evening_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("night_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("time_window_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("day_of_week", sa.Integer(), nullable=True),
        sa.Column("day_name", sa.Text(), nullable=True),
        sa.Column("is_weekend", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("month", sa.Integer(), nullable=True),
        sa.Column("week_of_year", sa.Integer(), nullable=True),
        sa.Column("days_since_first_seen", sa.Integer(), nullable=True),
        sa.Column("days_since_last_activity", sa.Integer(), nullable=True),
        sa.Column("records_prev_1d", sa.Integer(), server_default="0", nullable=False),
        sa.Column("records_prev_3d", sa.Integer(), server_default="0", nullable=False),
        sa.Column("records_prev_7d", sa.Integer(), server_default="0", nullable=False),
        sa.Column("records_prev_14d", sa.Integer(), server_default="0", nullable=False),
        sa.Column("records_prev_28d", sa.Integer(), server_default="0", nullable=False),
        sa.Column("avg_records_3d", sa.Float(), server_default="0", nullable=False),
        sa.Column("avg_records_7d", sa.Float(), server_default="0", nullable=False),
        sa.Column("avg_records_14d", sa.Float(), server_default="0", nullable=False),
        sa.Column("avg_records_28d", sa.Float(), server_default="0", nullable=False),
        sa.Column("active_days_prev_7d", sa.Integer(), server_default="0", nullable=False),
        sa.Column("active_days_prev_14d", sa.Integer(), server_default="0", nullable=False),
        sa.Column("active_days_prev_28d", sa.Integer(), server_default="0", nullable=False),
        sa.Column("same_weekday_avg_4w", sa.Float(), server_default="0", nullable=False),
        sa.Column("same_weekday_avg_all", sa.Float(), server_default="0", nullable=False),
        sa.Column("same_weekday_active_rate_4w", sa.Float(), server_default="0", nullable=False),
        sa.Column("recent_trend_7_vs_28", sa.Float(), server_default="1", nullable=False),
        sa.Column("recent_trend_3_vs_14", sa.Float(), server_default="1", nullable=False),
        sa.Column("late_night_share_7d", sa.Float(), server_default="0", nullable=False),
        sa.Column("early_morning_share_7d", sa.Float(), server_default="0", nullable=False),
        sa.Column("morning_peak_share_7d", sa.Float(), server_default="0", nullable=False),
        sa.Column("afternoon_share_7d", sa.Float(), server_default="0", nullable=False),
        sa.Column("evening_share_7d", sa.Float(), server_default="0", nullable=False),
        sa.Column("night_share_7d", sa.Float(), server_default="0", nullable=False),
        sa.Column("late_night_share_28d", sa.Float(), server_default="0", nullable=False),
        sa.Column("early_morning_share_28d", sa.Float(), server_default="0", nullable=False),
        sa.Column("morning_peak_share_28d", sa.Float(), server_default="0", nullable=False),
        sa.Column("afternoon_share_28d", sa.Float(), server_default="0", nullable=False),
        sa.Column("evening_share_28d", sa.Float(), server_default="0", nullable=False),
        sa.Column("night_share_28d", sa.Float(), server_default="0", nullable=False),
        sa.Column("avg_obstruction_28d", sa.Float(), server_default="0", nullable=False),
        sa.Column("avg_severity_28d", sa.Float(), server_default="0", nullable=False),
        sa.Column("avg_evidence_28d", sa.Float(), server_default="0", nullable=False),
        sa.Column("avg_multi_violation_share_28d", sa.Float(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["spatial_hotspot_id"], ["spatial_hotspots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dataset_id", "spatial_hotspot_id", "feature_date", name="uq_hotspot_daily_feature"),
    )
    for column in ("dataset_id", "spatial_hotspot_id", "feature_date", "hotspot_type", "police_station"):
        op.create_index(f"ix_hotspot_daily_features_{column}", "hotspot_daily_features", [column])

    op.create_table(
        "hotspot_predictions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("spatial_hotspot_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("prediction_date", sa.Date(), nullable=False),
        sa.Column("horizon_days", sa.Integer(), server_default="1", nullable=False),
        sa.Column("hotspot_type", sa.Text(), nullable=False),
        sa.Column("hotspot_key", sa.Text(), nullable=False),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("police_station", sa.Text(), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("baseline_risk_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("baseline_risk_level", sa.Text(), nullable=True),
        sa.Column("predicted_record_count", sa.Float(), server_default="0", nullable=False),
        sa.Column("predicted_risk_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("pics_f_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("predicted_risk_level", sa.Text(), server_default="low", nullable=False),
        sa.Column("confidence_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("confidence_label", sa.Text(), server_default="low", nullable=False),
        sa.Column("predicted_peak_windows", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("top_peak_window", sa.Text(), nullable=True),
        sa.Column("top_peak_window_label", sa.Text(), nullable=True),
        sa.Column("top_peak_window_probability", sa.Float(), server_default="0", nullable=False),
        sa.Column("score_breakdown", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("confidence_breakdown", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("explanation_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("explanation_text", sa.Text(), nullable=True),
        sa.Column("recommendation_text", sa.Text(), nullable=True),
        sa.Column("rank_overall", sa.Integer(), nullable=True),
        sa.Column("rank_within_type", sa.Integer(), nullable=True),
        sa.Column("rank_within_police_station", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["prediction_runs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["spatial_hotspot_id"], ["spatial_hotspots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("run_id", "spatial_hotspot_id", name="uq_hotspot_prediction_run_hotspot"),
    )
    for column in (
        "run_id",
        "dataset_id",
        "spatial_hotspot_id",
        "prediction_date",
        "predicted_risk_level",
        "confidence_label",
        "pics_f_score",
        "rank_overall",
        "hotspot_type",
        "police_station",
    ):
        op.create_index(f"ix_hotspot_predictions_{column}", "hotspot_predictions", [column])

    op.create_table(
        "prediction_backtests",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("model_name", sa.Text(), nullable=False),
        sa.Column("model_version", sa.Text(), nullable=False),
        sa.Column("evaluation_start_date", sa.Date(), nullable=False),
        sa.Column("evaluation_end_date", sa.Date(), nullable=False),
        sa.Column("validation_days", sa.Integer(), server_default="0", nullable=False),
        sa.Column("mae", sa.Float(), nullable=True),
        sa.Column("rmse", sa.Float(), nullable=True),
        sa.Column("median_absolute_error", sa.Float(), nullable=True),
        sa.Column("mean_absolute_percentage_error", sa.Float(), nullable=True),
        sa.Column("precision_at_10", sa.Float(), nullable=True),
        sa.Column("precision_at_25", sa.Float(), nullable=True),
        sa.Column("precision_at_50", sa.Float(), nullable=True),
        sa.Column("recall_at_25", sa.Float(), nullable=True),
        sa.Column("high_risk_precision", sa.Float(), nullable=True),
        sa.Column("high_risk_recall", sa.Float(), nullable=True),
        sa.Column("actual_top_k_definition", sa.Text(), nullable=True),
        sa.Column("metrics_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["prediction_runs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    for column in ("run_id", "dataset_id", "evaluation_start_date", "evaluation_end_date"):
        op.create_index(f"ix_prediction_backtests_{column}", "prediction_backtests", [column])


def downgrade() -> None:
    for column in ("run_id", "dataset_id", "evaluation_start_date", "evaluation_end_date"):
        op.drop_index(f"ix_prediction_backtests_{column}", table_name="prediction_backtests")
    op.drop_table("prediction_backtests")

    for column in (
        "run_id",
        "dataset_id",
        "spatial_hotspot_id",
        "prediction_date",
        "predicted_risk_level",
        "confidence_label",
        "pics_f_score",
        "rank_overall",
        "hotspot_type",
        "police_station",
    ):
        op.drop_index(f"ix_hotspot_predictions_{column}", table_name="hotspot_predictions")
    op.drop_table("hotspot_predictions")

    for column in ("dataset_id", "spatial_hotspot_id", "feature_date", "hotspot_type", "police_station"):
        op.drop_index(f"ix_hotspot_daily_features_{column}", table_name="hotspot_daily_features")
    op.drop_table("hotspot_daily_features")

    for column in ("dataset_id", "prediction_date", "status", "model_name", "model_version", "created_at"):
        op.drop_index(f"ix_prediction_runs_{column}", table_name="prediction_runs")
    op.drop_table("prediction_runs")
