from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.reports import EvaluationReportResponse, ReportContextResponse, ReportReadinessResponse
from app.services.evaluation_report_service import evaluation_report
from app.services.report_context_service import report_context_response, report_readiness_response
from app.services.report_export_service import enforcement_plan_csv

router = APIRouter()


@router.get("/reports/readiness", response_model=ReportReadinessResponse)
def get_report_readiness(
    dataset_id: UUID | None = None,
    prediction_run_id: UUID | None = None,
    plan_run_id: UUID | None = None,
    db: Session = Depends(get_db),
) -> ReportReadinessResponse:
    return report_readiness_response(db, dataset_id=dataset_id, prediction_run_id=prediction_run_id, plan_run_id=plan_run_id)


@router.get("/reports/context", response_model=ReportContextResponse)
def get_report_context(
    dataset_id: UUID | None = None,
    prediction_run_id: UUID | None = None,
    plan_run_id: UUID | None = None,
    db: Session = Depends(get_db),
) -> ReportContextResponse:
    return report_context_response(db, dataset_id=dataset_id, prediction_run_id=prediction_run_id, plan_run_id=plan_run_id)


@router.get("/reports/evaluation", response_model=EvaluationReportResponse)
def get_evaluation_report(
    dataset_id: UUID | None = None,
    prediction_run_id: UUID | None = None,
    plan_run_id: UUID | None = None,
    db: Session = Depends(get_db),
) -> EvaluationReportResponse:
    return evaluation_report(db, dataset_id=dataset_id, prediction_run_id=prediction_run_id, plan_run_id=plan_run_id)


@router.get("/reports/evaluation.json")
def download_evaluation_json(
    dataset_id: UUID | None = None,
    prediction_run_id: UUID | None = None,
    plan_run_id: UUID | None = None,
    db: Session = Depends(get_db),
) -> JSONResponse:
    report = evaluation_report(db, dataset_id=dataset_id, prediction_run_id=prediction_run_id, plan_run_id=plan_run_id)
    if report.report_metadata.plan_date and report.report_metadata.plan_short_id:
        filename = f"curbflow-evaluation-report-{report.report_metadata.plan_date.isoformat()}-{report.report_metadata.plan_short_id}.json"
    else:
        date_value = report.report_metadata.prediction_date.isoformat() if report.report_metadata.prediction_date else "partial"
        filename = f"curbflow-evaluation-report-{date_value}.json"
    return JSONResponse(
        content=jsonable_encoder(report),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/reports/enforcement-plan.csv")
def download_enforcement_plan_csv(
    plan_run_id: UUID | None = None,
    db: Session = Depends(get_db),
) -> Response:
    filename, payload = enforcement_plan_csv(db, plan_run_id=plan_run_id)
    return Response(
        content=payload,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
