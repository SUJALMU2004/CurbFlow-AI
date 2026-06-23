import uuid

from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, Integer, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.models.base import Base


class EnforcementPlanItem(Base):
    __tablename__ = "enforcement_plan_items"
    __table_args__ = (
        UniqueConstraint("plan_run_id", "prediction_id", name="uq_enforcement_plan_item_prediction"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_run_id = Column(UUID(as_uuid=True), ForeignKey("enforcement_plan_runs.id", ondelete="CASCADE"), nullable=False)
    plan_unit_id = Column(UUID(as_uuid=True), ForeignKey("enforcement_plan_units.id", ondelete="SET NULL"), nullable=True)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    prediction_run_id = Column(UUID(as_uuid=True), ForeignKey("prediction_runs.id", ondelete="CASCADE"), nullable=False)
    prediction_id = Column(UUID(as_uuid=True), ForeignKey("hotspot_predictions.id", ondelete="CASCADE"), nullable=False)
    spatial_hotspot_id = Column(UUID(as_uuid=True), ForeignKey("spatial_hotspots.id", ondelete="CASCADE"), nullable=False)
    plan_date = Column(Date, nullable=False)
    hotspot_type = Column(Text, nullable=False)
    display_name = Column(Text, nullable=False)
    police_station = Column(Text, nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    eps_score = Column(Float, nullable=False, default=0.0)
    priority_level = Column(Text, nullable=False)
    priority_label = Column(Text, nullable=False)
    pics_f_score = Column(Float, nullable=False, default=0.0)
    predicted_record_count = Column(Float, nullable=False, default=0.0)
    confidence_score = Column(Float, nullable=False, default=0.0)
    baseline_risk_score = Column(Float, nullable=False, default=0.0)
    recommended_time_window = Column(Text, nullable=False)
    recommended_time_window_label = Column(Text, nullable=False)
    secondary_time_window = Column(Text, nullable=True)
    secondary_time_window_label = Column(Text, nullable=True)
    action_type = Column(Text, nullable=False)
    action_label = Column(Text, nullable=False)
    reason_json = Column(JSONB, nullable=True)
    reason_text = Column(Text, nullable=True)
    recommendation_text = Column(Text, nullable=True)
    rank_overall = Column(Integer, nullable=True)
    rank_within_unit = Column(Integer, nullable=True)
    sequence_order = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    run = relationship("EnforcementPlanRun", back_populates="items")
    unit = relationship("EnforcementPlanUnit", back_populates="items")
