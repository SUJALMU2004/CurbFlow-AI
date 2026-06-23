from pathlib import Path
from uuid import UUID

import pandas as pd
from fastapi import HTTPException, UploadFile
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import ensure_database_available
from app.models.dataset import Dataset
from app.schemas.common import PaginatedResponse
from app.schemas.dataset import (
    DatasetCreateResponse,
    DatasetDetail,
    DatasetListItem,
    DatasetProcessResponse,
    DatasetProfileResponse,
)
from app.services.processing_service import process_dataset
from app.utils.file_utils import sanitize_filename, unique_stored_filename, validate_csv_filename
from app.utils.time_utils import utc_now

settings = get_settings()


async def save_uploaded_dataset(file: UploadFile, db: Session) -> DatasetCreateResponse:
    if not file.filename or not validate_csv_filename(file.filename):
        raise HTTPException(status_code=400, detail="Only .csv uploads are supported.")

    ensure_database_available(db)

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)

    original_filename = sanitize_filename(file.filename)
    stored_filename = unique_stored_filename(original_filename)
    file_path = upload_dir / stored_filename
    file_size = 0

    try:
        with file_path.open("wb") as destination:
            while chunk := await file.read(1024 * 1024):
                file_size += len(chunk)
                if file_size > settings.max_upload_bytes:
                    destination.close()
                    file_path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=413,
                        detail=f"CSV exceeds MAX_UPLOAD_MB={settings.MAX_UPLOAD_MB}.",
                    )
                destination.write(chunk)

        dataset = Dataset(
            name=Path(original_filename).stem,
            original_filename=original_filename,
            stored_filename=stored_filename,
            file_path=str(file_path),
            file_size_bytes=file_size,
            status="uploaded",
        )
        db.add(dataset)
        db.commit()
        db.refresh(dataset)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        db.rollback()
        file_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=503,
            detail="Database not connected. Configure PostgreSQL/PostGIS to enable dataset persistence.",
        ) from exc
    except Exception:
        file_path.unlink(missing_ok=True)
        raise

    return DatasetCreateResponse(
        dataset_id=dataset.id,
        filename=dataset.original_filename,
        file_size_bytes=dataset.file_size_bytes,
        status=dataset.status,
    )


def list_datasets(db: Session, limit: int, offset: int) -> PaginatedResponse[DatasetListItem]:
    ensure_database_available(db)
    total = db.query(func.count(Dataset.id)).scalar() or 0
    datasets = (
        db.query(Dataset)
        .order_by(Dataset.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return PaginatedResponse[DatasetListItem](
        total=total,
        limit=limit,
        offset=offset,
        items=[DatasetListItem.model_validate(dataset) for dataset in datasets],
    )


def get_dataset(db: Session, dataset_id: UUID) -> Dataset:
    ensure_database_available(db)
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found.")
    return dataset


def get_dataset_detail(db: Session, dataset_id: UUID) -> DatasetDetail:
    return DatasetDetail.model_validate(get_dataset(db, dataset_id))


def get_dataset_count_safe(db: Session) -> int:
    try:
        ensure_database_available(db)
        return db.query(func.count(Dataset.id)).scalar() or 0
    except Exception:
        return 0


def profile_dataset(db: Session, dataset_id: UUID) -> DatasetProfileResponse:
    dataset = get_dataset(db, dataset_id)
    file_path = Path(dataset.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Stored CSV file was not found.")

    row_count = 0
    columns: list[str] = []
    date_min = None
    date_max = None

    try:
        reader = pd.read_csv(file_path, chunksize=50_000, low_memory=False)
        for chunk in reader:
            if not columns:
                columns = [str(column) for column in chunk.columns]
            row_count += len(chunk)

            if "created_datetime" in chunk.columns:
                parsed_dates = pd.to_datetime(chunk["created_datetime"], errors="coerce", utc=True).dropna()
                if not parsed_dates.empty:
                    chunk_min = parsed_dates.min().to_pydatetime()
                    chunk_max = parsed_dates.max().to_pydatetime()
                    date_min = chunk_min if date_min is None or chunk_min < date_min else date_min
                    date_max = chunk_max if date_max is None or chunk_max > date_max else date_max
    except pd.errors.EmptyDataError:
        columns = []
        row_count = 0
    except Exception as exc:
        dataset.status = "failed"
        dataset.profile_json = {"error": str(exc), "profiled_at": utc_now().isoformat()}
        db.commit()
        raise HTTPException(status_code=400, detail="CSV could not be profiled safely.") from exc

    dataset.row_count = row_count
    dataset.date_min = date_min
    dataset.date_max = date_max
    dataset.status = "profiled"
    dataset.profile_json = {
        "columns": columns,
        "profiled_at": utc_now().isoformat(),
        "phase": "phase_1_light_profile",
    }
    db.commit()
    db.refresh(dataset)

    return DatasetProfileResponse(
        dataset_id=dataset.id,
        status=dataset.status,
        row_count=row_count,
        columns=columns,
        date_min=date_min,
        date_max=date_max,
    )


def create_processing_job(db: Session, dataset_id: UUID) -> DatasetProcessResponse:
    result = process_dataset(db=db, dataset_id=dataset_id)
    return DatasetProcessResponse(
        dataset_id=result.dataset_id,
        job_id=result.job_id,
        status=result.status,
        processed_rows=result.processed_rows,
        cleaned_rows=result.cleaned_rows,
        invalid_rows=result.invalid_rows,
        message=result.message,
    )
