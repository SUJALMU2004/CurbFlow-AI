from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import ensure_database_available
from app.models.data_quality_issue import DataQualityIssue
from app.schemas.data_quality import QualityIssue, QualityIssuesResponse


def _summary_counts(db: Session, dataset_id: UUID, column) -> dict[str, int]:
    rows = (
        db.query(column, func.count(DataQualityIssue.id))
        .filter(DataQualityIssue.dataset_id == dataset_id)
        .group_by(column)
        .all()
    )
    return {str(key): int(count) for key, count in rows}


def list_quality_issues(
    db: Session,
    dataset_id: UUID,
    limit: int,
    offset: int,
    issue_type: str | None = None,
    issue_severity: str | None = None,
) -> QualityIssuesResponse:
    ensure_database_available(db)
    query = db.query(DataQualityIssue).filter(DataQualityIssue.dataset_id == dataset_id)
    if issue_type:
        query = query.filter(DataQualityIssue.issue_type == issue_type)
    if issue_severity:
        query = query.filter(DataQualityIssue.issue_severity == issue_severity)

    total = query.count()
    items = (
        query.order_by(DataQualityIssue.created_at.desc(), DataQualityIssue.source_row_number.asc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return QualityIssuesResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[QualityIssue.model_validate(item) for item in items],
        issue_summary=_summary_counts(db, dataset_id, DataQualityIssue.issue_type),
        severity_summary=_summary_counts(db, dataset_id, DataQualityIssue.issue_severity),
    )

