from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.processing import ProcessingJobStatus
from app.services.processing_service import get_job_status_response

router = APIRouter()


@router.get("/{job_id}", response_model=ProcessingJobStatus)
def get_processing_job(job_id: UUID, db: Session = Depends(get_db)) -> ProcessingJobStatus:
    return get_job_status_response(db=db, job_id=job_id)

