from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ProcessingResult(BaseModel):
    dataset_id: UUID
    job_id: UUID
    status: str
    processed_rows: int
    cleaned_rows: int
    invalid_rows: int
    message: str


class ProcessingJobStatus(BaseModel):
    job_id: UUID
    dataset_id: UUID
    job_type: str
    status: str
    progress_percent: int
    message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = None

    model_config = ConfigDict(from_attributes=True)

