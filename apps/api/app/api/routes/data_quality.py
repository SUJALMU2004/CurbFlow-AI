from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.data_quality import QualityIssuesResponse
from app.services.data_quality_service import list_quality_issues

router = APIRouter()


@router.get("/datasets/{dataset_id}/quality-issues", response_model=QualityIssuesResponse)
def get_quality_issues(
    dataset_id: UUID,
    issue_type: str | None = None,
    issue_severity: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> QualityIssuesResponse:
    return list_quality_issues(
        db=db,
        dataset_id=dataset_id,
        issue_type=issue_type,
        issue_severity=issue_severity,
        limit=limit,
        offset=offset,
    )
