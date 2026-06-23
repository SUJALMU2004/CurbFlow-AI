"""Enforcement planner tables.

Revision ID: 0006_enforcement_planner
Revises: 0005_prediction
Create Date: 2026-06-23
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0006_enforcement_planner"
down_revision: Union[str, None] = "0005_prediction"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "enforcement_plan_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("prediction_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("planner_name", sa.Text(), nullable=False),
        sa.Column("planner_version", sa.Text(), nullable=False),
        sa.Column("plan_date", sa.Date(), nullable=False),
        sa.Column("planning_mode", sa.Text(), nullable=False),
        sa.Column("config_hash", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("config_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("summary_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("max_items", sa.Integer(), server_default="50", nullable=False),
        sa.Column("effective_max_items", sa.Integer(), server_default="48", nullable=False),
        sa.Column("planning_units_requested", sa.Integer(), server_default="6", nullable=False),
        sa.Column("max_items_per_unit", sa.Integer(), server_default="8", nullable=False),
        sa.Column("planning_units_created", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total_selected_items", sa.Integer(), server_default="0", nullable=False),
        sa.Column("junction_items", sa.Integer(), server_default="0", nullable=False),
        sa.Column("hidden_grid_items", sa.Integer(), server_default="0", nullable=False),
        sa.Column("urgent_priority_items", sa.Integer(), server_default="0", nullable=False),
        sa.Column("high_priority_items", sa.Integer(), server_default="0", nullable=False),
        sa.Column("priority_watch_items", sa.Integer(), server_default="0", nullable=False),
        sa.Column("monitor_items", sa.Integer(), server_default="0", nullable=False),
        sa.Column("predicted_records_covered", sa.Float(), server_default="0", nullable=False),
        sa.Column("average_eps", sa.Float(), server_default="0", nullable=False),
        sa.Column("average_pics_f", sa.Float(), server_default="0", nullable=False),
        sa.Column("average_confidence", sa.Float(), server_default="0", nullable=False),
        sa.Column("top_police_station", sa.Text(), nullable=True),
        sa.Column("top_time_window", sa.Text(), nullable=True),
        sa.Column("top_time_window_label", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["prediction_run_id"], ["prediction_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "dataset_id",
            "prediction_run_id",
            "plan_date",
            "planner_name",
            "planner_version",
            "planning_mode",
            "config_hash",
            name="uq_enforcement_plan_config",
        ),
    )
    op.create_index("ix_enforcement_plan_runs_config_hash", "enforcement_plan_runs", ["config_hash"])
    op.create_index("ix_enforcement_plan_runs_dataset_id", "enforcement_plan_runs", ["dataset_id"])
    op.create_index("ix_enforcement_plan_runs_prediction_run_id", "enforcement_plan_runs", ["prediction_run_id"])
    op.create_index("ix_enforcement_plan_runs_status_completed", "enforcement_plan_runs", ["status", "completed_at"])

    op.create_table(
        "enforcement_plan_units",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("plan_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("prediction_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("unit_number", sa.Integer(), nullable=False),
        sa.Column("unit_label", sa.Text(), nullable=False),
        sa.Column("police_station", sa.Text(), nullable=False),
        sa.Column("recommended_time_window", sa.Text(), nullable=False),
        sa.Column("recommended_time_window_label", sa.Text(), nullable=False),
        sa.Column("item_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("predicted_records_covered", sa.Float(), server_default="0", nullable=False),
        sa.Column("total_eps", sa.Float(), server_default="0", nullable=False),
        sa.Column("average_eps", sa.Float(), server_default="0", nullable=False),
        sa.Column("average_pics_f", sa.Float(), server_default="0", nullable=False),
        sa.Column("average_confidence", sa.Float(), server_default="0", nullable=False),
        sa.Column("top_zone_names", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plan_run_id"], ["enforcement_plan_runs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["prediction_run_id"], ["prediction_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("plan_run_id", "unit_number", name="uq_enforcement_plan_unit_number"),
    )
    op.create_index("ix_enforcement_plan_units_plan_run_id", "enforcement_plan_units", ["plan_run_id"])
    op.create_index("ix_enforcement_plan_units_station_time", "enforcement_plan_units", ["police_station", "recommended_time_window"])

    op.create_table(
        "enforcement_plan_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("plan_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("plan_unit_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("prediction_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("prediction_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("spatial_hotspot_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("plan_date", sa.Date(), nullable=False),
        sa.Column("hotspot_type", sa.Text(), nullable=False),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("police_station", sa.Text(), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("eps_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("priority_level", sa.Text(), nullable=False),
        sa.Column("priority_label", sa.Text(), nullable=False),
        sa.Column("pics_f_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("predicted_record_count", sa.Float(), server_default="0", nullable=False),
        sa.Column("confidence_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("baseline_risk_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("recommended_time_window", sa.Text(), nullable=False),
        sa.Column("recommended_time_window_label", sa.Text(), nullable=False),
        sa.Column("secondary_time_window", sa.Text(), nullable=True),
        sa.Column("secondary_time_window_label", sa.Text(), nullable=True),
        sa.Column("action_type", sa.Text(), nullable=False),
        sa.Column("action_label", sa.Text(), nullable=False),
        sa.Column("reason_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("reason_text", sa.Text(), nullable=True),
        sa.Column("recommendation_text", sa.Text(), nullable=True),
        sa.Column("rank_overall", sa.Integer(), nullable=True),
        sa.Column("rank_within_unit", sa.Integer(), nullable=True),
        sa.Column("sequence_order", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plan_run_id"], ["enforcement_plan_runs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plan_unit_id"], ["enforcement_plan_units.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["prediction_id"], ["hotspot_predictions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["prediction_run_id"], ["prediction_runs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["spatial_hotspot_id"], ["spatial_hotspots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("plan_run_id", "prediction_id", name="uq_enforcement_plan_item_prediction"),
    )
    op.create_index("ix_enforcement_plan_items_plan_run_id", "enforcement_plan_items", ["plan_run_id"])
    op.create_index("ix_enforcement_plan_items_plan_unit_id", "enforcement_plan_items", ["plan_unit_id"])
    op.create_index("ix_enforcement_plan_items_priority", "enforcement_plan_items", ["priority_level"])
    op.create_index("ix_enforcement_plan_items_station_time", "enforcement_plan_items", ["police_station", "recommended_time_window"])


def downgrade() -> None:
    op.drop_index("ix_enforcement_plan_items_station_time", table_name="enforcement_plan_items")
    op.drop_index("ix_enforcement_plan_items_priority", table_name="enforcement_plan_items")
    op.drop_index("ix_enforcement_plan_items_plan_unit_id", table_name="enforcement_plan_items")
    op.drop_index("ix_enforcement_plan_items_plan_run_id", table_name="enforcement_plan_items")
    op.drop_table("enforcement_plan_items")
    op.drop_index("ix_enforcement_plan_units_station_time", table_name="enforcement_plan_units")
    op.drop_index("ix_enforcement_plan_units_plan_run_id", table_name="enforcement_plan_units")
    op.drop_table("enforcement_plan_units")
    op.drop_index("ix_enforcement_plan_runs_status_completed", table_name="enforcement_plan_runs")
    op.drop_index("ix_enforcement_plan_runs_prediction_run_id", table_name="enforcement_plan_runs")
    op.drop_index("ix_enforcement_plan_runs_dataset_id", table_name="enforcement_plan_runs")
    op.drop_index("ix_enforcement_plan_runs_config_hash", table_name="enforcement_plan_runs")
    op.drop_table("enforcement_plan_runs")
