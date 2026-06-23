from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.dataset import (
    DatasetCreateResponse,
    DatasetDetail,
    DatasetListItem,
    DatasetProcessResponse,
    DatasetProfileResponse,
)
from app.schemas.spatial import SpatialGenerationResponse
from app.schemas.summary import (
    ProcessingSummaryResponse,
    TimeSummaryResponse,
    ValidationSummaryResponse,
    VehicleSummaryResponse,
    ViolationSummaryResponse,
)
from app.services import dataset_service
from app.services import spatial_intelligence_service
from app.services import summary_service

router = APIRouter()


@router.post("/upload", response_model=DatasetCreateResponse, status_code=201)
async def upload_dataset(file: UploadFile = File(...), db: Session = Depends(get_db)) -> DatasetCreateResponse:
    return await dataset_service.save_uploaded_dataset(file=file, db=db)


@router.get("", response_model=PaginatedResponse[DatasetListItem])
def list_datasets(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> PaginatedResponse[DatasetListItem]:
    return dataset_service.list_datasets(db=db, limit=limit, offset=offset)


@router.get("/{dataset_id}", response_model=DatasetDetail)
def get_dataset(dataset_id: UUID, db: Session = Depends(get_db)) -> DatasetDetail:
    return dataset_service.get_dataset_detail(db=db, dataset_id=dataset_id)


@router.post("/{dataset_id}/profile", response_model=DatasetProfileResponse)
def profile_dataset(dataset_id: UUID, db: Session = Depends(get_db)) -> DatasetProfileResponse:
    return dataset_service.profile_dataset(db=db, dataset_id=dataset_id)


@router.post("/{dataset_id}/process", response_model=DatasetProcessResponse)
def create_processing_job(dataset_id: UUID, db: Session = Depends(get_db)) -> DatasetProcessResponse:
    return dataset_service.create_processing_job(db=db, dataset_id=dataset_id)


@router.post("/{dataset_id}/generate-spatial-intelligence", response_model=SpatialGenerationResponse)
def generate_spatial_intelligence(dataset_id: UUID, db: Session = Depends(get_db)) -> SpatialGenerationResponse:
    return spatial_intelligence_service.generate_spatial_intelligence(db=db, dataset_id=dataset_id)


@router.get("/{dataset_id}/processing-summary", response_model=ProcessingSummaryResponse)
def get_processing_summary(dataset_id: UUID, db: Session = Depends(get_db)) -> ProcessingSummaryResponse:
    return summary_service.get_processing_summary(db=db, dataset_id=dataset_id)


@router.get("/{dataset_id}/validation-summary", response_model=ValidationSummaryResponse)
def get_validation_summary(dataset_id: UUID, db: Session = Depends(get_db)) -> ValidationSummaryResponse:
    return summary_service.get_validation_summary(db=db, dataset_id=dataset_id)


@router.get("/{dataset_id}/vehicle-summary", response_model=VehicleSummaryResponse)
def get_vehicle_summary(dataset_id: UUID, db: Session = Depends(get_db)) -> VehicleSummaryResponse:
    return summary_service.get_vehicle_summary(db=db, dataset_id=dataset_id)


@router.get("/{dataset_id}/violation-summary", response_model=ViolationSummaryResponse)
def get_violation_summary(dataset_id: UUID, db: Session = Depends(get_db)) -> ViolationSummaryResponse:
    return summary_service.get_violation_summary(db=db, dataset_id=dataset_id)


@router.get("/{dataset_id}/time-summary", response_model=TimeSummaryResponse)
def get_time_summary(dataset_id: UUID, db: Session = Depends(get_db)) -> TimeSummaryResponse:
    return summary_service.get_time_summary(db=db, dataset_id=dataset_id)
