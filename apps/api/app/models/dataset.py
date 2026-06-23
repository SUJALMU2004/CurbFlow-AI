from datetime import datetime
import uuid

from sqlalchemy import BigInteger, Column, DateTime, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.models.base import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    file_path = Column(String(1024), nullable=False)
    file_size_bytes = Column(BigInteger, nullable=False)
    row_count = Column(Integer, nullable=True)
    date_min = Column(DateTime(timezone=True), nullable=True)
    date_max = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(50), nullable=False, default="uploaded")
    profile_json = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    processing_jobs = relationship("ProcessingJob", back_populates="dataset", cascade="all, delete-orphan")

