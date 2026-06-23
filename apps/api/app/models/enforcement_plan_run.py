import uuid

from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, Integer, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.models.base import Base


class EnforcementPlanRun(Base):
    __tablename__ = "enforcement_plan_runs"
    __table_args__ = (
        UniqueConstraint(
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

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    prediction_run_id = Column(UUID(as_uuid=True), ForeignKey("prediction_runs.id", ondelete="CASCADE"), nullable=False)
    planner_name = Column(Text, nullable=False)
    planner_version = Column(Text, nullable=False)
    plan_date = Column(Date, nullable=False)
    planning_mode = Column(Text, nullable=False)
    config_hash = Column(Text, nullable=False)
    status = Column(Text, nullable=False)
    message = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    config_json = Column(JSONB, nullable=True)
    summary_json = Column(JSONB, nullable=True)
    max_items = Column(Integer, nullable=False, default=50)
    effective_max_items = Column(Integer, nullable=False, default=48)
    planning_units_requested = Column(Integer, nullable=False, default=6)
    max_items_per_unit = Column(Integer, nullable=False, default=8)
    planning_units_created = Column(Integer, nullable=False, default=0)
    total_selected_items = Column(Integer, nullable=False, default=0)
    junction_items = Column(Integer, nullable=False, default=0)
    hidden_grid_items = Column(Integer, nullable=False, default=0)
    urgent_priority_items = Column(Integer, nullable=False, default=0)
    high_priority_items = Column(Integer, nullable=False, default=0)
    priority_watch_items = Column(Integer, nullable=False, default=0)
    monitor_items = Column(Integer, nullable=False, default=0)
    predicted_records_covered = Column(Float, nullable=False, default=0.0)
    average_eps = Column(Float, nullable=False, default=0.0)
    average_pics_f = Column(Float, nullable=False, default=0.0)
    average_confidence = Column(Float, nullable=False, default=0.0)
    top_police_station = Column(Text, nullable=True)
    top_time_window = Column(Text, nullable=True)
    top_time_window_label = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    units = relationship("EnforcementPlanUnit", back_populates="run", cascade="all, delete-orphan")
    items = relationship("EnforcementPlanItem", back_populates="run", cascade="all, delete-orphan")

