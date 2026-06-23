import uuid

from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, Integer, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.models.base import Base


class PredictionBacktest(Base):
    __tablename__ = "prediction_backtests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("prediction_runs.id", ondelete="CASCADE"), nullable=False)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    model_name = Column(Text, nullable=False)
    model_version = Column(Text, nullable=False)
    evaluation_start_date = Column(Date, nullable=False)
    evaluation_end_date = Column(Date, nullable=False)
    validation_days = Column(Integer, nullable=False, default=0)
    mae = Column(Float, nullable=True)
    rmse = Column(Float, nullable=True)
    median_absolute_error = Column(Float, nullable=True)
    mean_absolute_percentage_error = Column(Float, nullable=True)
    precision_at_10 = Column(Float, nullable=True)
    precision_at_25 = Column(Float, nullable=True)
    precision_at_50 = Column(Float, nullable=True)
    recall_at_25 = Column(Float, nullable=True)
    high_risk_precision = Column(Float, nullable=True)
    high_risk_recall = Column(Float, nullable=True)
    actual_top_k_definition = Column(Text, nullable=True)
    metrics_json = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    run = relationship("PredictionRun", back_populates="backtests")
