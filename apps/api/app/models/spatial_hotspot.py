import uuid

from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, Integer, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.models.base import Base


class SpatialHotspot(Base):
    __tablename__ = "spatial_hotspots"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    hotspot_key = Column(Text, nullable=False)
    hotspot_type = Column(Text, nullable=False)
    display_name = Column(Text, nullable=False)
    police_station = Column(Text, nullable=True)
    junction_name = Column(Text, nullable=True)
    corridor_name = Column(Text, nullable=True)
    grid_id = Column(Text, nullable=True)
    grid_resolution = Column(Text, nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    total_records = Column(Integer, nullable=False, default=0)
    active_days = Column(Integer, nullable=False, default=0)
    records_per_active_day = Column(Float, nullable=False, default=0.0)
    first_seen_date = Column(Date, nullable=True)
    last_seen_date = Column(Date, nullable=True)
    avg_vehicle_obstruction = Column(Float, nullable=False, default=0.0)
    avg_violation_severity = Column(Float, nullable=False, default=0.0)
    avg_evidence_confidence = Column(Float, nullable=False, default=0.0)
    morning_peak_records = Column(Integer, nullable=False, default=0)
    morning_peak_share = Column(Float, nullable=False, default=0.0)
    weekend_records = Column(Integer, nullable=False, default=0)
    weekend_share = Column(Float, nullable=False, default=0.0)
    multi_violation_records = Column(Integer, nullable=False, default=0)
    multi_violation_share = Column(Float, nullable=False, default=0.0)
    repeat_vehicle_count = Column(Integer, nullable=False, default=0)
    repeat_vehicle_share = Column(Float, nullable=False, default=0.0)
    approved_records = Column(Integer, nullable=False, default=0)
    rejected_records = Column(Integer, nullable=False, default=0)
    unvalidated_records = Column(Integer, nullable=False, default=0)
    top_vehicle_types = Column(JSONB, nullable=True)
    top_violation_types = Column(JSONB, nullable=True)
    time_window_summary = Column(JSONB, nullable=True)
    day_of_week_summary = Column(JSONB, nullable=True)
    score_breakdown = Column(JSONB, nullable=True)
    baseline_risk_score = Column(Float, nullable=False, default=0.0)
    risk_level = Column(Text, nullable=False, default="low")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
