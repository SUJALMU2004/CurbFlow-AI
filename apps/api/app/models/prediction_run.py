import uuid

from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, Integer, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.models.base import Base


class PredictionRun(Base):
    __tablename__ = "prediction_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    run_type = Column(Text, nullable=False)
    model_name = Column(Text, nullable=False)
    model_version = Column(Text, nullable=False)
    prediction_date = Column(Date, nullable=False)
    horizon_days = Column(Integer, nullable=False, default=1)
    status = Column(Text, nullable=False)
    message = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    spatial_hotspots_count = Column(Integer, nullable=False, default=0)
    eligible_hotspots_count = Column(Integer, nullable=False, default=0)
    feature_rows_count = Column(Integer, nullable=False, default=0)
    predictions_count = Column(Integer, nullable=False, default=0)
    low_risk_count = Column(Integer, nullable=False, default=0)
    moderate_risk_count = Column(Integer, nullable=False, default=0)
    high_risk_count = Column(Integer, nullable=False, default=0)
    critical_risk_count = Column(Integer, nullable=False, default=0)
    avg_pics_f_score = Column(Float, nullable=False, default=0.0)
    avg_confidence_score = Column(Float, nullable=False, default=0.0)
    train_start_date = Column(Date, nullable=True)
    train_end_date = Column(Date, nullable=True)
    validation_start_date = Column(Date, nullable=True)
    validation_end_date = Column(Date, nullable=True)
    metrics_json = Column(JSONB, nullable=True)
    config_json = Column(JSONB, nullable=True)
    started_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    predictions = relationship("HotspotPrediction", back_populates="run", cascade="all, delete-orphan")
    backtests = relationship("PredictionBacktest", back_populates="run", cascade="all, delete-orphan")
