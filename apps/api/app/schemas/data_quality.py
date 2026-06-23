from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class QualityIssue(BaseModel):
    id: UUID
    dataset_id: UUID
    cleaned_record_id: UUID | None = None
    source_row_number: int | None = None
    issue_type: str
    issue_severity: str
    issue_message: str
    field_name: str | None = None
    raw_value: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class QualityIssuesResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[QualityIssue]
    issue_summary: dict[str, int]
    severity_summary: dict[str, int]

