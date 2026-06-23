from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from uuid import UUID, uuid4
import logging

import pandas as pd
from fastapi import HTTPException
from sqlalchemy import delete, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import ensure_database_available
from app.models.data_quality_issue import DataQualityIssue
from app.models.corridor_intelligence import CorridorIntelligence
from app.models.dataset import Dataset
from app.models.processing_job import ProcessingJob
from app.models.processing_summary import DatasetProcessingSummary
from app.models.spatial_hotspot import SpatialHotspot
from app.models.violation_cleaned import ViolationCleaned
from app.models.violation_exploded import ViolationExploded
from app.schemas.processing import ProcessingJobStatus, ProcessingResult
from app.services.cleaning_service import build_cleaned_row
from app.services.feature_engineering_service import update_postgis_geometry
from app.services.summary_service import build_processing_summary
from app.utils.normalization import normalize_column_name
from app.utils.time_utils import utc_now

logger = logging.getLogger(__name__)
CHUNK_SIZE = 25_000
STALE_ZERO_PROGRESS_MINUTES = 5


def get_job_status(db: Session, job_id: UUID) -> ProcessingJob | None:
    return db.get(ProcessingJob, job_id)


def get_job_status_response(db: Session, job_id: UUID) -> ProcessingJobStatus:
    ensure_database_available(db)
    job = get_job_status(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Processing job not found.")
    return ProcessingJobStatus(
        job_id=job.id,
        dataset_id=job.dataset_id,
        job_type=job.job_type,
        status=job.status,
        progress_percent=job.progress_percent,
        message=job.message,
        started_at=job.started_at,
        completed_at=job.completed_at,
        error_message=job.error_message,
    )


def _create_job(db: Session, dataset_id: UUID) -> ProcessingJob:
    job = ProcessingJob(
        dataset_id=dataset_id,
        job_type="process_dataset",
        status="queued",
        progress_percent=0,
        message="Processing job created",
    )
    db.add(job)
    db.flush()
    return job


def _guard_active_jobs(db: Session, dataset_id: UUID) -> None:
    cutoff = utc_now() - timedelta(minutes=STALE_ZERO_PROGRESS_MINUTES)
    stale_jobs = (
        db.query(ProcessingJob)
        .filter(
            ProcessingJob.dataset_id == dataset_id,
            ProcessingJob.status.in_(["queued", "running"]),
            ProcessingJob.progress_percent == 0,
            ProcessingJob.created_at < cutoff,
        )
        .all()
    )
    for job in stale_jobs:
        job.status = "failed"
        job.completed_at = utc_now()
        job.message = "Marked failed because the synchronous processing request did not advance."
        job.error_message = "Stale zero-progress processing job superseded by a later request."
    if stale_jobs:
        db.flush()

    active_job = (
        db.query(ProcessingJob)
        .filter(
            ProcessingJob.dataset_id == dataset_id,
            ProcessingJob.status.in_(["queued", "running"]),
        )
        .order_by(ProcessingJob.created_at.desc())
        .first()
    )
    if active_job:
        raise HTTPException(
            status_code=409,
            detail="Dataset processing is already running. Check the processing job before starting another run.",
        )


def _delete_previous_outputs(db: Session, dataset_id: UUID) -> None:
    db.execute(delete(CorridorIntelligence).where(CorridorIntelligence.dataset_id == dataset_id))
    db.execute(delete(SpatialHotspot).where(SpatialHotspot.dataset_id == dataset_id))
    db.execute(delete(DataQualityIssue).where(DataQualityIssue.dataset_id == dataset_id))
    db.execute(delete(ViolationExploded).where(ViolationExploded.dataset_id == dataset_id))
    db.execute(delete(ViolationCleaned).where(ViolationCleaned.dataset_id == dataset_id))
    db.execute(delete(DatasetProcessingSummary).where(DatasetProcessingSummary.dataset_id == dataset_id))


def _normalize_chunk_columns(chunk: pd.DataFrame) -> pd.DataFrame:
    chunk = chunk.copy()
    chunk.columns = [normalize_column_name(column) for column in chunk.columns]
    return chunk


def _bulk_insert(db: Session, table, rows: list[dict]) -> None:
    if rows:
        db.execute(table.insert(), rows)


def _mark_duplicate_records(db: Session, dataset_id: UUID) -> int:
    duplicate_rows = db.execute(
        text(
            """
            SELECT id, source_row_number, record_hash
            FROM violation_records_cleaned
            WHERE dataset_id = :dataset_id
              AND record_hash IN (
                SELECT record_hash
                FROM violation_records_cleaned
                WHERE dataset_id = :dataset_id
                GROUP BY record_hash
                HAVING count(*) > 1
              )
            """
        ),
        {"dataset_id": str(dataset_id)},
    ).mappings().all()

    if not duplicate_rows:
        return 0

    db.execute(
        text(
            """
            UPDATE violation_records_cleaned
            SET data_quality_flags =
                CASE
                    WHEN data_quality_flags ? 'possible_duplicate' THEN data_quality_flags
                    ELSE data_quality_flags || '["possible_duplicate"]'::jsonb
                END
            WHERE dataset_id = :dataset_id
              AND record_hash IN (
                SELECT record_hash
                FROM violation_records_cleaned
                WHERE dataset_id = :dataset_id
                GROUP BY record_hash
                HAVING count(*) > 1
              )
            """
        ),
        {"dataset_id": str(dataset_id)},
    )

    issues = [
        {
            "id": uuid4(),
            "dataset_id": dataset_id,
            "cleaned_record_id": row["id"],
            "source_row_number": row["source_row_number"],
            "issue_type": "possible_duplicate",
            "issue_severity": "low",
            "issue_message": "Record hash appears more than once in this dataset.",
            "field_name": "record_hash",
            "raw_value": row["record_hash"],
        }
        for row in duplicate_rows
    ]
    _bulk_insert(db, DataQualityIssue.__table__, issues)
    return len(duplicate_rows)


def process_dataset(db: Session, dataset_id: UUID) -> ProcessingResult:
    ensure_database_available(db)
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    file_path = Path(dataset.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Stored CSV file was not found.")

    _guard_active_jobs(db, dataset_id)
    job = _create_job(db, dataset_id)
    dataset.status = "processing"
    job.status = "running"
    job.started_at = utc_now()
    job.message = "Processing dataset"
    job.progress_percent = 0
    db.commit()
    db.refresh(job)

    total_rows = int(dataset.row_count or 0)
    processed_rows = 0
    cleaned_rows = 0
    invalid_rows = 0

    logger.info("Processing started dataset_id=%s file_path=%s", dataset_id, file_path)

    try:
        _delete_previous_outputs(db, dataset_id)
        db.commit()

        reader = pd.read_csv(file_path, chunksize=CHUNK_SIZE, low_memory=False)
        for chunk_number, chunk in enumerate(reader, start=1):
            normalized_chunk = _normalize_chunk_columns(chunk)
            cleaned_records: list[dict] = []
            exploded_records: list[dict] = []
            quality_issues: list[dict] = []

            for local_index, row in enumerate(normalized_chunk.to_dict(orient="records"), start=1):
                source_row_number = processed_rows + local_index
                try:
                    row_result = build_cleaned_row(dataset_id, source_row_number, row)
                    cleaned_records.append(row_result.cleaned_record)
                    exploded_records.extend(row_result.exploded_violations)
                    quality_issues.extend(row_result.quality_issues)
                except Exception as exc:
                    invalid_rows += 1
                    logger.warning("Skipping unreadable row dataset_id=%s source_row=%s error=%s", dataset_id, source_row_number, exc)
                    quality_issues.append(
                        {
                            "id": uuid4(),
                            "dataset_id": dataset_id,
                            "cleaned_record_id": None,
                            "source_row_number": source_row_number,
                            "issue_type": "unreadable_row",
                            "issue_severity": "critical",
                            "issue_message": "Row could not be converted into a cleaned record.",
                            "field_name": None,
                            "raw_value": str(exc)[:500],
                        }
                    )

            _bulk_insert(db, ViolationCleaned.__table__, cleaned_records)
            _bulk_insert(db, ViolationExploded.__table__, exploded_records)
            _bulk_insert(db, DataQualityIssue.__table__, quality_issues)

            processed_rows += len(chunk)
            cleaned_rows += len(cleaned_records)
            job.progress_percent = min(99, int((processed_rows / total_rows) * 100)) if total_rows else 0
            job.message = f"Processed {processed_rows} of {total_rows or 'unknown'} rows"
            db.commit()

            logger.info(
                "Processed chunk dataset_id=%s chunk=%s rows=%s cleaned=%s issues=%s",
                dataset_id,
                chunk_number,
                len(chunk),
                len(cleaned_records),
                len(quality_issues),
            )

        update_postgis_geometry(db, "violation_records_cleaned", str(dataset_id))
        update_postgis_geometry(db, "violation_types_exploded", str(dataset_id))
        duplicate_rows = _mark_duplicate_records(db, dataset_id)
        summary = build_processing_summary(db, dataset_id, total_rows or processed_rows, invalid_rows)

        dataset.status = "processed"
        dataset.profile_json = {
            **(dataset.profile_json or {}),
            "phase": "phase_2_processed",
            "processing_summary": {
                "processed_rows": processed_rows,
                "cleaned_rows": cleaned_rows,
                "invalid_rows": invalid_rows,
                "duplicate_records": duplicate_rows,
            },
        }
        job.status = "completed"
        job.progress_percent = 100
        job.completed_at = utc_now()
        job.message = "Dataset processed successfully"
        db.commit()

        logger.info("Processing completed dataset_id=%s processed=%s cleaned=%s", dataset_id, processed_rows, cleaned_rows)
        return ProcessingResult(
            dataset_id=dataset_id,
            job_id=job.id,
            status="completed",
            processed_rows=processed_rows,
            cleaned_rows=summary.cleaned_rows,
            invalid_rows=summary.invalid_rows,
            message="Dataset processed successfully",
        )
    except pd.errors.EmptyDataError as exc:
        db.rollback()
        return _fail_processing(db, dataset, job, "CSV is empty or unreadable.", exc)
    except (SQLAlchemyError, Exception) as exc:
        db.rollback()
        return _fail_processing(db, dataset, job, "Dataset processing failed.", exc)


def _fail_processing(db: Session, dataset: Dataset, job: ProcessingJob, message: str, exc: Exception) -> ProcessingResult:
    dataset.status = "failed"
    job.status = "failed"
    job.error_message = str(exc)[:1000]
    job.completed_at = utc_now()
    job.message = message
    db.commit()
    logger.exception("Processing failed dataset_id=%s", dataset.id)
    return ProcessingResult(
        dataset_id=dataset.id,
        job_id=job.id,
        status="failed",
        processed_rows=0,
        cleaned_rows=0,
        invalid_rows=0,
        message=message,
    )
