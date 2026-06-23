import uuid

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.models.base import Base


class EnforcementPlanUnit(Base):
    __tablename__ = "enforcement_plan_units"
    __table_args__ = (
        UniqueConstraint("plan_run_id", "unit_number", name="uq_enforcement_plan_unit_number"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_run_id = Column(UUID(as_uuid=True), ForeignKey("enforcement_plan_runs.id", ondelete="CASCADE"), nullable=False)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    prediction_run_id = Column(UUID(as_uuid=True), ForeignKey("prediction_runs.id", ondelete="CASCADE"), nullable=False)
    unit_number = Column(Integer, nullable=False)
    unit_label = Column(Text, nullable=False)
    police_station = Column(Text, nullable=False)
    recommended_time_window = Column(Text, nullable=False)
    recommended_time_window_label = Column(Text, nullable=False)
    item_count = Column(Integer, nullable=False, default=0)
    predicted_records_covered = Column(Float, nullable=False, default=0.0)
    total_eps = Column(Float, nullable=False, default=0.0)
    average_eps = Column(Float, nullable=False, default=0.0)
    average_pics_f = Column(Float, nullable=False, default=0.0)
    average_confidence = Column(Float, nullable=False, default=0.0)
    top_zone_names = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    run = relationship("EnforcementPlanRun", back_populates="units")
    items = relationship("EnforcementPlanItem", back_populates="unit")

