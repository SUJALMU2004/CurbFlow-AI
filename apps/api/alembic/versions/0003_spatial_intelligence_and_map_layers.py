"""Spatial intelligence and map layers.

Revision ID: 0003_spatial
Revises: 0002_data_intelligence
Create Date: 2026-06-21
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0003_spatial"
down_revision: Union[str, None] = "0002_data_intelligence"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.create_table(
        "spatial_hotspots",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("hotspot_key", sa.Text(), nullable=False),
        sa.Column("hotspot_type", sa.Text(), nullable=False),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("police_station", sa.Text(), nullable=True),
        sa.Column("junction_name", sa.Text(), nullable=True),
        sa.Column("corridor_name", sa.Text(), nullable=True),
        sa.Column("grid_id", sa.Text(), nullable=True),
        sa.Column("grid_resolution", sa.Text(), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("total_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("active_days", sa.Integer(), server_default="0", nullable=False),
        sa.Column("records_per_active_day", sa.Float(), server_default="0", nullable=False),
        sa.Column("first_seen_date", sa.Date(), nullable=True),
        sa.Column("last_seen_date", sa.Date(), nullable=True),
        sa.Column("avg_vehicle_obstruction", sa.Float(), server_default="0", nullable=False),
        sa.Column("avg_violation_severity", sa.Float(), server_default="0", nullable=False),
        sa.Column("avg_evidence_confidence", sa.Float(), server_default="0", nullable=False),
        sa.Column("morning_peak_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("morning_peak_share", sa.Float(), server_default="0", nullable=False),
        sa.Column("weekend_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("weekend_share", sa.Float(), server_default="0", nullable=False),
        sa.Column("multi_violation_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("multi_violation_share", sa.Float(), server_default="0", nullable=False),
        sa.Column("repeat_vehicle_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("repeat_vehicle_share", sa.Float(), server_default="0", nullable=False),
        sa.Column("approved_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("rejected_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("unvalidated_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("top_vehicle_types", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("top_violation_types", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("time_window_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("day_of_week_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("score_breakdown", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("baseline_risk_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("risk_level", sa.Text(), server_default="low", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dataset_id", "hotspot_key", "hotspot_type", name="uq_spatial_hotspot_key_type"),
    )
    op.execute("ALTER TABLE spatial_hotspots ADD COLUMN centroid_geom geometry(Point, 4326) NULL")
    op.execute("ALTER TABLE spatial_hotspots ADD COLUMN area_geom geometry(Polygon, 4326) NULL")

    for column in (
        "dataset_id",
        "hotspot_key",
        "hotspot_type",
        "risk_level",
        "police_station",
        "junction_name",
        "corridor_name",
        "baseline_risk_score",
        "total_records",
        "active_days",
    ):
        op.create_index(f"ix_spatial_hotspots_{column}", "spatial_hotspots", [column])
    op.create_index("ix_spatial_hotspots_centroid_geom", "spatial_hotspots", ["centroid_geom"], postgresql_using="gist")
    op.create_index("ix_spatial_hotspots_area_geom", "spatial_hotspots", ["area_geom"], postgresql_using="gist")

    op.create_table(
        "corridor_intelligence",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("corridor_key", sa.Text(), nullable=False),
        sa.Column("corridor_name", sa.Text(), nullable=False),
        sa.Column("police_stations", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("total_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("active_days", sa.Integer(), server_default="0", nullable=False),
        sa.Column("records_per_active_day", sa.Float(), server_default="0", nullable=False),
        sa.Column("hidden_grid_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("junction_hotspot_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("avg_vehicle_obstruction", sa.Float(), server_default="0", nullable=False),
        sa.Column("avg_violation_severity", sa.Float(), server_default="0", nullable=False),
        sa.Column("avg_evidence_confidence", sa.Float(), server_default="0", nullable=False),
        sa.Column("morning_peak_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("morning_peak_share", sa.Float(), server_default="0", nullable=False),
        sa.Column("weekend_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("weekend_share", sa.Float(), server_default="0", nullable=False),
        sa.Column("top_vehicle_types", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("top_violation_types", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("time_window_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("centroid_latitude", sa.Float(), nullable=True),
        sa.Column("centroid_longitude", sa.Float(), nullable=True),
        sa.Column("corridor_risk_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("risk_level", sa.Text(), server_default="low", nullable=False),
        sa.Column("score_breakdown", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dataset_id", "corridor_key", name="uq_corridor_dataset_key"),
    )
    op.execute("ALTER TABLE corridor_intelligence ADD COLUMN centroid_geom geometry(Point, 4326) NULL")
    for column in ("dataset_id", "corridor_key", "corridor_name", "risk_level", "corridor_risk_score"):
        op.create_index(f"ix_corridor_intelligence_{column}", "corridor_intelligence", [column])
    op.create_index("ix_corridor_intelligence_centroid_geom", "corridor_intelligence", ["centroid_geom"], postgresql_using="gist")


def downgrade() -> None:
    op.drop_index("ix_corridor_intelligence_centroid_geom", table_name="corridor_intelligence")
    for column in ("dataset_id", "corridor_key", "corridor_name", "risk_level", "corridor_risk_score"):
        op.drop_index(f"ix_corridor_intelligence_{column}", table_name="corridor_intelligence")
    op.drop_table("corridor_intelligence")

    op.drop_index("ix_spatial_hotspots_area_geom", table_name="spatial_hotspots")
    op.drop_index("ix_spatial_hotspots_centroid_geom", table_name="spatial_hotspots")
    for column in (
        "dataset_id",
        "hotspot_key",
        "hotspot_type",
        "risk_level",
        "police_station",
        "junction_name",
        "corridor_name",
        "baseline_risk_score",
        "total_records",
        "active_days",
    ):
        op.drop_index(f"ix_spatial_hotspots_{column}", table_name="spatial_hotspots")
    op.drop_table("spatial_hotspots")
