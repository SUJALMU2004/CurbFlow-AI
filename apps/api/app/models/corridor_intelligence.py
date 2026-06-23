import uuid

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.models.base import Base


class CorridorIntelligence(Base):
    __tablename__ = "corridor_intelligence"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    corridor_key = Column(Text, nullable=False)
    corridor_name = Column(Text, nullable=False)
    police_stations = Column(JSONB, nullable=True)
    total_records = Column(Integer, nullable=False, default=0)
    active_days = Column(Integer, nullable=False, default=0)
    records_per_active_day = Column(Float, nullable=False, default=0.0)
    hidden_grid_count = Column(Integer, nullable=False, default=0)
    junction_hotspot_count = Column(Integer, nullable=False, default=0)
    avg_vehicle_obstruction = Column(Float, nullable=False, default=0.0)
    avg_violation_severity = Column(Float, nullable=False, default=0.0)
    avg_evidence_confidence = Column(Float, nullable=False, default=0.0)
    morning_peak_records = Column(Integer, nullable=False, default=0)
    morning_peak_share = Column(Float, nullable=False, default=0.0)
    weekend_records = Column(Integer, nullable=False, default=0)
    weekend_share = Column(Float, nullable=False, default=0.0)
    top_vehicle_types = Column(JSONB, nullable=True)
    top_violation_types = Column(JSONB, nullable=True)
    time_window_summary = Column(JSONB, nullable=True)
    centroid_latitude = Column(Float, nullable=True)
    centroid_longitude = Column(Float, nullable=True)
    corridor_risk_score = Column(Float, nullable=False, default=0.0)
    risk_level = Column(Text, nullable=False, default="low")
    score_breakdown = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
