import uuid

from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import Base


class ViolationExploded(Base):
    __tablename__ = "violation_types_exploded"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    cleaned_record_id = Column(UUID(as_uuid=True), ForeignKey("violation_records_cleaned.id", ondelete="CASCADE"), nullable=False)
    source_row_number = Column(Integer, nullable=False)
    violation_type = Column(Text, nullable=True)
    normalized_violation_type = Column(Text, nullable=False)
    violation_severity_weight = Column(Float, nullable=False, default=1.0)
    violation_category = Column(Text, nullable=True)
    created_datetime_ist = Column(DateTime(timezone=True), nullable=True)
    created_date = Column(Date, nullable=True)
    created_hour = Column(Integer, nullable=True)
    time_window = Column(Text, nullable=True)
    police_station = Column(Text, nullable=True)
    junction_name = Column(Text, nullable=True)
    is_named_junction = Column(Boolean, nullable=False, default=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    cleaned_record = relationship("ViolationCleaned", back_populates="exploded_violations")

