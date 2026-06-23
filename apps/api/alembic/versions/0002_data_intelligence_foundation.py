"""Data intelligence foundation.

Revision ID: 0002_data_intelligence
Revises: 0001_initial_schema
Create Date: 2026-06-21
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0002_data_intelligence"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.create_table(
        "violation_records_cleaned",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_row_number", sa.Integer(), nullable=False),
        sa.Column("record_hash", sa.Text(), nullable=False),
        sa.Column("raw_reference_id", sa.Text(), nullable=True),
        sa.Column("created_datetime_utc", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_datetime_ist", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_date", sa.Date(), nullable=True),
        sa.Column("created_hour", sa.Integer(), nullable=True),
        sa.Column("day_of_week", sa.Integer(), nullable=True),
        sa.Column("day_name", sa.Text(), nullable=True),
        sa.Column("is_weekend", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("month", sa.Integer(), nullable=True),
        sa.Column("time_window", sa.Text(), nullable=True),
        sa.Column("time_window_label", sa.Text(), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("police_station", sa.Text(), nullable=True),
        sa.Column("junction_name", sa.Text(), nullable=True),
        sa.Column("is_named_junction", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("hotspot_seed_type", sa.Text(), nullable=True),
        sa.Column("location_text", sa.Text(), nullable=True),
        sa.Column("normalized_location_text", sa.Text(), nullable=True),
        sa.Column("vehicle_type_raw", sa.Text(), nullable=True),
        sa.Column("updated_vehicle_type_raw", sa.Text(), nullable=True),
        sa.Column("effective_vehicle_type", sa.Text(), nullable=True),
        sa.Column("vehicle_obstruction_score", sa.Float(), server_default="1.5", nullable=False),
        sa.Column("violation_type_raw", sa.Text(), nullable=True),
        sa.Column("violation_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("primary_violation", sa.Text(), nullable=True),
        sa.Column("violation_severity_score", sa.Float(), server_default="1.0", nullable=False),
        sa.Column("multi_violation_complexity", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("validation_status", sa.Text(), nullable=True),
        sa.Column("evidence_confidence_score", sa.Float(), server_default="0.4", nullable=False),
        sa.Column("data_sent_to_scita", sa.Boolean(), nullable=True),
        sa.Column("scita_status_normalized", sa.Text(), nullable=True),
        sa.Column("device_id", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Text(), nullable=True),
        sa.Column("anonymized_vehicle_id", sa.Text(), nullable=True),
        sa.Column("location_quality_score", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("data_quality_flags", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.execute(
        "ALTER TABLE violation_records_cleaned "
        "ADD COLUMN geom geometry(Point, 4326) NULL"
    )
    for column in (
        "dataset_id",
        "created_date",
        "created_hour",
        "police_station",
        "junction_name",
        "is_named_junction",
        "effective_vehicle_type",
        "validation_status",
        "time_window",
        "record_hash",
    ):
        op.create_index(f"ix_vrc_{column}", "violation_records_cleaned", [column])
    op.create_index("ix_vrc_geom", "violation_records_cleaned", ["geom"], postgresql_using="gist")

    op.create_table(
        "violation_types_exploded",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("cleaned_record_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_row_number", sa.Integer(), nullable=False),
        sa.Column("violation_type", sa.Text(), nullable=True),
        sa.Column("normalized_violation_type", sa.Text(), nullable=False),
        sa.Column("violation_severity_weight", sa.Float(), server_default="1.0", nullable=False),
        sa.Column("violation_category", sa.Text(), nullable=True),
        sa.Column("created_datetime_ist", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_date", sa.Date(), nullable=True),
        sa.Column("created_hour", sa.Integer(), nullable=True),
        sa.Column("time_window", sa.Text(), nullable=True),
        sa.Column("police_station", sa.Text(), nullable=True),
        sa.Column("junction_name", sa.Text(), nullable=True),
        sa.Column("is_named_junction", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["cleaned_record_id"], ["violation_records_cleaned.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.execute(
        "ALTER TABLE violation_types_exploded "
        "ADD COLUMN geom geometry(Point, 4326) NULL"
    )
    for column in (
        "dataset_id",
        "cleaned_record_id",
        "normalized_violation_type",
        "police_station",
        "created_date",
        "time_window",
    ):
        op.create_index(f"ix_vte_{column}", "violation_types_exploded", [column])
    op.create_index("ix_vte_geom", "violation_types_exploded", ["geom"], postgresql_using="gist")

    op.create_table(
        "dataset_processing_summaries",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("total_rows", sa.Integer(), server_default="0", nullable=False),
        sa.Column("processed_rows", sa.Integer(), server_default="0", nullable=False),
        sa.Column("cleaned_rows", sa.Integer(), server_default="0", nullable=False),
        sa.Column("invalid_rows", sa.Integer(), server_default="0", nullable=False),
        sa.Column("records_with_valid_coordinates", sa.Integer(), server_default="0", nullable=False),
        sa.Column("records_with_invalid_coordinates", sa.Integer(), server_default="0", nullable=False),
        sa.Column("records_with_missing_timestamp", sa.Integer(), server_default="0", nullable=False),
        sa.Column("records_with_missing_vehicle_type", sa.Integer(), server_default="0", nullable=False),
        sa.Column("records_with_missing_violation_type", sa.Integer(), server_default="0", nullable=False),
        sa.Column("date_min_utc", sa.DateTime(timezone=True), nullable=True),
        sa.Column("date_max_utc", sa.DateTime(timezone=True), nullable=True),
        sa.Column("date_min_ist", sa.DateTime(timezone=True), nullable=True),
        sa.Column("date_max_ist", sa.DateTime(timezone=True), nullable=True),
        sa.Column("named_junction_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("no_junction_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("unique_police_stations", sa.Integer(), server_default="0", nullable=False),
        sa.Column("unique_junctions", sa.Integer(), server_default="0", nullable=False),
        sa.Column("unique_vehicle_types", sa.Integer(), server_default="0", nullable=False),
        sa.Column("unique_effective_vehicle_types", sa.Integer(), server_default="0", nullable=False),
        sa.Column("unique_anonymized_vehicles", sa.Integer(), server_default="0", nullable=False),
        sa.Column("unique_devices", sa.Integer(), server_default="0", nullable=False),
        sa.Column("unique_created_by_users", sa.Integer(), server_default="0", nullable=False),
        sa.Column("approved_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("rejected_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("unvalidated_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("duplicate_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("processing_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("scita_sent_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("scita_not_sent_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("scita_unknown_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("multi_violation_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("single_violation_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("vehicle_type_correction_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("vehicle_type_correction_rate", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("average_evidence_confidence", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("average_vehicle_obstruction", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("average_violation_severity", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("summary_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dataset_id", name="uq_dataset_processing_summaries_dataset_id"),
    )
    op.create_index("ix_dps_dataset_id", "dataset_processing_summaries", ["dataset_id"], unique=True)

    op.create_table(
        "data_quality_issues",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("cleaned_record_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("source_row_number", sa.Integer(), nullable=True),
        sa.Column("issue_type", sa.Text(), nullable=False),
        sa.Column("issue_severity", sa.Text(), nullable=False),
        sa.Column("issue_message", sa.Text(), nullable=False),
        sa.Column("field_name", sa.Text(), nullable=True),
        sa.Column("raw_value", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["cleaned_record_id"], ["violation_records_cleaned.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    for column in ("dataset_id", "issue_type", "issue_severity", "source_row_number"):
        op.create_index(f"ix_dqi_{column}", "data_quality_issues", [column])


def downgrade() -> None:
    for column in ("dataset_id", "issue_type", "issue_severity", "source_row_number"):
        op.drop_index(f"ix_dqi_{column}", table_name="data_quality_issues")
    op.drop_table("data_quality_issues")
    op.drop_index("ix_dps_dataset_id", table_name="dataset_processing_summaries")
    op.drop_table("dataset_processing_summaries")
    op.drop_index("ix_vte_geom", table_name="violation_types_exploded")
    for column in (
        "dataset_id",
        "cleaned_record_id",
        "normalized_violation_type",
        "police_station",
        "created_date",
        "time_window",
    ):
        op.drop_index(f"ix_vte_{column}", table_name="violation_types_exploded")
    op.drop_table("violation_types_exploded")
    op.drop_index("ix_vrc_geom", table_name="violation_records_cleaned")
    for column in (
        "dataset_id",
        "created_date",
        "created_hour",
        "police_station",
        "junction_name",
        "is_named_junction",
        "effective_vehicle_type",
        "validation_status",
        "time_window",
        "record_hash",
    ):
        op.drop_index(f"ix_vrc_{column}", table_name="violation_records_cleaned")
    op.drop_table("violation_records_cleaned")
