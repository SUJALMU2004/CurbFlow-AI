"""Add cleanup indexes for Phase 3 regeneration

Revision ID: 0004_cleanup_idx
Revises: 0003_spatial
Create Date: 2026-06-22 12:00:00.000000
"""

from alembic import op


revision = "0004_cleanup_idx"
down_revision = "0003_spatial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_dqi_cleaned_record_id",
        "data_quality_issues",
        ["cleaned_record_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_dqi_cleaned_record_id", table_name="data_quality_issues")
