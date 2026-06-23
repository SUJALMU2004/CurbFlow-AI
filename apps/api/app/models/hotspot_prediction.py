import uuid

from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, Integer, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.models.base import Base


class HotspotPrediction(Base):
    __tablename__ = "hotspot_predictions"
    __table_args__ = (
        UniqueConstraint("run_id", "spatial_hotspot_id", name="uq_hotspot_prediction_run_hotspot"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("prediction_runs.id", ondelete="CASCADE"), nullable=False)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    spatial_hotspot_id = Column(UUID(as_uuid=True), ForeignKey("spatial_hotspots.id", ondelete="CASCADE"), nullable=False)
    prediction_date = Column(Date, nullable=False)
    horizon_days = Column(Integer, nullable=False, default=1)
    hotspot_type = Column(Text, nullable=False)
    hotspot_key = Column(Text, nullable=False)
    display_name = Column(Text, nullable=False)
    police_station = Column(Text, nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    baseline_risk_score = Column(Float, nullable=False, default=0.0)
    baseline_risk_level = Column(Text, nullable=True)
    predicted_record_count = Column(Float, nullable=False, default=0.0)
    predicted_risk_score = Column(Float, nullable=False, default=0.0)
    pics_f_score = Column(Float, nullable=False, default=0.0)
    predicted_risk_level = Column(Text, nullable=False, default="low")
    confidence_score = Column(Float, nullable=False, default=0.0)
    confidence_label = Column(Text, nullable=False, default="low")
    predicted_peak_windows = Column(JSONB, nullable=True)
    top_peak_window = Column(Text, nullable=True)
    top_peak_window_label = Column(Text, nullable=True)
    top_peak_window_probability = Column(Float, nullable=False, default=0.0)
    score_breakdown = Column(JSONB, nullable=True)
    confidence_breakdown = Column(JSONB, nullable=True)
    explanation_json = Column(JSONB, nullable=True)
    explanation_text = Column(Text, nullable=True)
    recommendation_text = Column(Text, nullable=True)
    rank_overall = Column(Integer, nullable=True)
    rank_within_type = Column(Integer, nullable=True)
    rank_within_police_station = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    run = relationship("PredictionRun", back_populates="predictions")
