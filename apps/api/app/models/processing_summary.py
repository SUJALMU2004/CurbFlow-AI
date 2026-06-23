import uuid

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, func
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.models.base import Base


class DatasetProcessingSummary(Base):
    __tablename__ = "dataset_processing_summaries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, unique=True)
    total_rows = Column(Integer, nullable=False, default=0)
    processed_rows = Column(Integer, nullable=False, default=0)
    cleaned_rows = Column(Integer, nullable=False, default=0)
    invalid_rows = Column(Integer, nullable=False, default=0)
    records_with_valid_coordinates = Column(Integer, nullable=False, default=0)
    records_with_invalid_coordinates = Column(Integer, nullable=False, default=0)
    records_with_missing_timestamp = Column(Integer, nullable=False, default=0)
    records_with_missing_vehicle_type = Column(Integer, nullable=False, default=0)
    records_with_missing_violation_type = Column(Integer, nullable=False, default=0)
    date_min_utc = Column(DateTime(timezone=True), nullable=True)
    date_max_utc = Column(DateTime(timezone=True), nullable=True)
    date_min_ist = Column(DateTime(timezone=True), nullable=True)
    date_max_ist = Column(DateTime(timezone=True), nullable=True)
    named_junction_records = Column(Integer, nullable=False, default=0)
    no_junction_records = Column(Integer, nullable=False, default=0)
    unique_police_stations = Column(Integer, nullable=False, default=0)
    unique_junctions = Column(Integer, nullable=False, default=0)
    unique_vehicle_types = Column(Integer, nullable=False, default=0)
    unique_effective_vehicle_types = Column(Integer, nullable=False, default=0)
    unique_anonymized_vehicles = Column(Integer, nullable=False, default=0)
    unique_devices = Column(Integer, nullable=False, default=0)
    unique_created_by_users = Column(Integer, nullable=False, default=0)
    approved_records = Column(Integer, nullable=False, default=0)
    rejected_records = Column(Integer, nullable=False, default=0)
    unvalidated_records = Column(Integer, nullable=False, default=0)
    duplicate_records = Column(Integer, nullable=False, default=0)
    processing_records = Column(Integer, nullable=False, default=0)
    scita_sent_records = Column(Integer, nullable=False, default=0)
    scita_not_sent_records = Column(Integer, nullable=False, default=0)
    scita_unknown_records = Column(Integer, nullable=False, default=0)
    multi_violation_records = Column(Integer, nullable=False, default=0)
    single_violation_records = Column(Integer, nullable=False, default=0)
    vehicle_type_correction_count = Column(Integer, nullable=False, default=0)
    vehicle_type_correction_rate = Column(Float, nullable=False, default=0.0)
    average_evidence_confidence = Column(Float, nullable=False, default=0.0)
    average_vehicle_obstruction = Column(Float, nullable=False, default=0.0)
    average_violation_severity = Column(Float, nullable=False, default=0.0)
    summary_json = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

