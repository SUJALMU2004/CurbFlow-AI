import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Integer, Text, func
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class DataQualityIssue(Base):
    __tablename__ = "data_quality_issues"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    cleaned_record_id = Column(UUID(as_uuid=True), ForeignKey("violation_records_cleaned.id", ondelete="CASCADE"), nullable=True)
    source_row_number = Column(Integer, nullable=True)
    issue_type = Column(Text, nullable=False)
    issue_severity = Column(Text, nullable=False)
    issue_message = Column(Text, nullable=False)
    field_name = Column(Text, nullable=True)
    raw_value = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
