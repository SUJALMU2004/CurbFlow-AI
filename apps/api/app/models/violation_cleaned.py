from datetime import datetime
import uuid

from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.models.base import Base


class ViolationCleaned(Base):
    __tablename__ = "violation_records_cleaned"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    source_row_number = Column(Integer, nullable=False)
    record_hash = Column(Text, nullable=False)
    raw_reference_id = Column(Text, nullable=True)
    created_datetime_utc = Column(DateTime(timezone=True), nullable=True)
    created_datetime_ist = Column(DateTime(timezone=True), nullable=True)
    created_date = Column(Date, nullable=True)
    created_hour = Column(Integer, nullable=True)
    day_of_week = Column(Integer, nullable=True)
    day_name = Column(Text, nullable=True)
    is_weekend = Column(Boolean, nullable=False, default=False)
    month = Column(Integer, nullable=True)
    time_window = Column(Text, nullable=True)
    time_window_label = Column(Text, nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    police_station = Column(Text, nullable=True)
    junction_name = Column(Text, nullable=True)
    is_named_junction = Column(Boolean, nullable=False, default=False)
    hotspot_seed_type = Column(Text, nullable=True)
    location_text = Column(Text, nullable=True)
    normalized_location_text = Column(Text, nullable=True)
    vehicle_type_raw = Column(Text, nullable=True)
    updated_vehicle_type_raw = Column(Text, nullable=True)
    effective_vehicle_type = Column(Text, nullable=True)
    vehicle_obstruction_score = Column(Float, nullable=False, default=1.5)
    violation_type_raw = Column(Text, nullable=True)
    violation_count = Column(Integer, nullable=False, default=0)
    primary_violation = Column(Text, nullable=True)
    violation_severity_score = Column(Float, nullable=False, default=1.0)
    multi_violation_complexity = Column(Float, nullable=False, default=0.0)
    validation_status = Column(Text, nullable=True)
    evidence_confidence_score = Column(Float, nullable=False, default=0.4)
    data_sent_to_scita = Column(Boolean, nullable=True)
    scita_status_normalized = Column(Text, nullable=True)
    device_id = Column(Text, nullable=True)
    created_by_id = Column(Text, nullable=True)
    anonymized_vehicle_id = Column(Text, nullable=True)
    location_quality_score = Column(Float, nullable=False, default=0.0)
    data_quality_flags = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    exploded_violations = relationship("ViolationExploded", back_populates="cleaned_record", cascade="all, delete-orphan")

