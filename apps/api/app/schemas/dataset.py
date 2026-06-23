from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DatasetCreateResponse(BaseModel):
    dataset_id: UUID
    filename: str
    file_size_bytes: int
    status: str


class DatasetProfileResponse(BaseModel):
    dataset_id: UUID
    status: str
    row_count: int
    columns: list[str]
    date_min: datetime | None = None
    date_max: datetime | None = None


class DatasetListItem(BaseModel):
    id: UUID
    name: str
    original_filename: str
    file_size_bytes: int
    row_count: int | None = None
    status: str
    created_at: datetime
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class DatasetDetail(BaseModel):
    id: UUID
    name: str
    original_filename: str
    stored_filename: str
    file_size_bytes: int
    row_count: int | None = None
    date_min: datetime | None = None
    date_max: datetime | None = None
    status: str
    profile_json: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DatasetProcessResponse(BaseModel):
    dataset_id: UUID
    job_id: UUID
    status: str
    processed_rows: int | None = None
    cleaned_rows: int | None = None
    invalid_rows: int | None = None
    message: str
