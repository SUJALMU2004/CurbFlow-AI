from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import distinct, func
from sqlalchemy.orm import Session

from app.models.corridor_intelligence import CorridorIntelligence
from app.models.data_quality_issue import DataQualityIssue
from app.models.dataset import Dataset
from app.models.enforcement_plan_item import EnforcementPlanItem
from app.models.enforcement_plan_run import EnforcementPlanRun
from app.models.enforcement_plan_unit import EnforcementPlanUnit
from app.models.hotspot_prediction import HotspotPrediction
from app.models.prediction_backtest import PredictionBacktest
from app.models.prediction_run import PredictionRun
from app.models.processing_summary import DatasetProcessingSummary
from app.models.spatial_hotspot import SpatialHotspot
from app.models.violation_cleaned import ViolationCleaned
from app.models.violation_exploded import ViolationExploded
from app.schemas.reports import (
    DataQualitySummary,
    DatasetSummary,
    EnforcementSummaryReport,
    EvaluationReportResponse,
    ExecutiveSummary,
    HiddenBottleneckReportSummary,
    MethodologySection,
    PredictionSummaryReport,
    PredictionTopItem,
    QualityIssueBreakdownItem,
    ReportDataLineage,
    ReportMetadata,
    ReportPlanningUnit,
    ReportPriorityItem,
    SpatialSummary,
    TopSpatialItem,
)
from app.services.report_context_service import (
    is_custom_plan,
    is_global_default_plan,
    report_readiness_response,
    resolve_report_context,
)


def evaluation_report(
    db: Session,
    dataset_id: UUID | None = None,
    prediction_run_id: UUID | None = None,
    plan_run_id: UUID | None = None,
) -> EvaluationReportResponse:
    resolved = resolve_report_context(db, dataset_id=dataset_id, prediction_run_id=prediction_run_id, plan_run_id=plan_run_id)
    dataset = resolved.dataset
    prediction_run = resolved.prediction_run
    plan_run = resolved.plan_run
    readiness = report_readiness_response(db, dataset_id=dataset_id, prediction_run_id=prediction_run_id, plan_run_id=plan_run_id)

    dataset_summary = _dataset_summary(db, dataset)
    data_quality_summary = _data_quality_summary(db, dataset, dataset_summary)
    spatial_summary = _spatial_summary(db, dataset)
    prediction_summary = _prediction_summary(db, prediction_run)
    enforcement_summary = _enforcement_summary(plan_run)
    planning_units = _planning_units(db, plan_run)
    top_items = _top_priority_items(db, plan_run, limit=50)
    hidden_summary = _hidden_summary(plan_run, top_items)

    metadata = _metadata(dataset, prediction_run, plan_run, resolved.selection_reason)
    executive = _executive_summary(dataset_summary, spatial_summary, prediction_summary, enforcement_summary)
    return EvaluationReportResponse(
        report_metadata=metadata,
        executive_summary=executive,
        dataset_summary=dataset_summary,
        data_quality_summary=data_quality_summary,
        spatial_summary=spatial_summary,
        prediction_summary=prediction_summary,
        enforcement_summary=enforcement_summary,
        planning_units=planning_units,
        top_priority_items=top_items,
        hidden_bottleneck_summary=hidden_summary,
        methodology=_methodology(),
        limitations=_limitations(),
        recommended_actions=_recommended_actions(readiness.report_ready, prediction_run, plan_run),
        data_lineage=_lineage(dataset, prediction_run, plan_run),
        readiness=readiness,
    )


def _metadata(
    dataset: Dataset | None,
    prediction_run: PredictionRun | None,
    plan_run: EnforcementPlanRun | None,
    reason: str,
) -> ReportMetadata:
    return ReportMetadata(
        report_title="CurbFlow AI Evaluation Report",
        report_subtitle="Parking-induced congestion intelligence and enforcement priority planning",
        generated_at=datetime.now(timezone.utc),
        dataset_id=dataset.id if dataset else None,
        dataset_name=dataset.original_filename if dataset else None,
        dataset_status=dataset.status if dataset else None,
        prediction_run_id=prediction_run.id if prediction_run else None,
        plan_run_id=plan_run.id if plan_run else None,
        plan_date=plan_run.plan_date if plan_run else None,
        prediction_date=prediction_run.prediction_date if prediction_run else None,
        planning_mode=plan_run.planning_mode if plan_run else None,
        planner_version=plan_run.planner_version if plan_run else None,
        config_hash_short=plan_run.config_hash[:8] if plan_run else None,
        plan_short_id=str(plan_run.id)[:8] if plan_run else None,
        prediction_run_short_id=str(prediction_run.id)[:8] if prediction_run else None,
        dataset_short_id=str(dataset.id)[:8] if dataset else None,
        report_context_reason=reason,
        is_global_default_plan=is_global_default_plan(plan_run) if plan_run else False,
        is_custom_plan=is_custom_plan(plan_run) if plan_run else False,
    )


def _dataset_summary(db: Session, dataset: Dataset | None) -> DatasetSummary:
    if dataset is None:
        return DatasetSummary()
    summary = db.query(DatasetProcessingSummary).filter(DatasetProcessingSummary.dataset_id == dataset.id).one_or_none()
    quality_count = int(db.query(func.count(DataQualityIssue.id)).filter(DataQualityIssue.dataset_id == dataset.id).scalar() or 0)
    exploded_count = int(db.query(func.count(ViolationExploded.id)).filter(ViolationExploded.dataset_id == dataset.id).scalar() or 0)
    police_station_count = int(db.query(func.count(distinct(ViolationCleaned.police_station))).filter(ViolationCleaned.dataset_id == dataset.id).scalar() or 0)
    vehicle_type_count = int(db.query(func.count(distinct(ViolationCleaned.effective_vehicle_type))).filter(ViolationCleaned.dataset_id == dataset.id).scalar() or 0)
    violation_type_count = int(db.query(func.count(distinct(ViolationExploded.normalized_violation_type))).filter(ViolationExploded.dataset_id == dataset.id).scalar() or 0)
    return DatasetSummary(
        dataset_id=dataset.id,
        dataset_name=dataset.original_filename,
        status=dataset.status,
        uploaded_at=dataset.created_at,
        processed_at=summary.updated_at if summary else dataset.updated_at,
        date_start=(summary.date_min_ist.date() if summary and summary.date_min_ist else dataset.date_min.date() if dataset.date_min else None),
        date_end=(summary.date_max_ist.date() if summary and summary.date_max_ist else dataset.date_max.date() if dataset.date_max else None),
        raw_rows=summary.total_rows if summary else dataset.row_count,
        cleaned_rows=summary.cleaned_rows if summary else None,
        exploded_violation_rows=exploded_count,
        valid_coordinate_rows=summary.records_with_valid_coordinates if summary else None,
        duplicate_records_flagged=summary.duplicate_records if summary else None,
        quality_issue_count=quality_count,
        police_station_count=summary.unique_police_stations if summary else police_station_count,
        vehicle_type_count=summary.unique_effective_vehicle_types if summary else vehicle_type_count,
        violation_type_count=violation_type_count,
    )


def _data_quality_summary(db: Session, dataset: Dataset | None, dataset_summary: DatasetSummary) -> DataQualitySummary:
    if dataset is None:
        return DataQualitySummary(quality_notes=_quality_notes())
    rows = (
        db.query(DataQualityIssue.issue_type, DataQualityIssue.issue_severity, func.count(DataQualityIssue.id))
        .filter(DataQualityIssue.dataset_id == dataset.id)
        .group_by(DataQualityIssue.issue_type, DataQualityIssue.issue_severity)
        .order_by(func.count(DataQualityIssue.id).desc())
        .all()
    )
    by_type: Counter[str] = Counter()
    breakdown: list[QualityIssueBreakdownItem] = []
    for issue_type, severity, count in rows:
        count_int = int(count or 0)
        by_type[issue_type] += count_int
        breakdown.append(QualityIssueBreakdownItem(issue_type=issue_type, severity=severity, count=count_int))
    return DataQualitySummary(
        total_quality_issues=dataset_summary.quality_issue_count,
        duplicate_records=dataset_summary.duplicate_records_flagged,
        invalid_coordinates=by_type.get("invalid_coordinates") or by_type.get("invalid_coordinate") or 0,
        unknown_vehicle_types=by_type.get("unknown_vehicle_type") or by_type.get("unknown_vehicle_types") or 0,
        missing_police_station=by_type.get("missing_police_station") or 0,
        missing_junction_name=by_type.get("missing_junction_name") or by_type.get("no_junction") or 0,
        quality_issue_breakdown=breakdown[:20],
        quality_notes=_quality_notes(),
    )


def _spatial_summary(db: Session, dataset: Dataset | None) -> SpatialSummary:
    if dataset is None:
        return SpatialSummary(spatial_method_note=_spatial_note())
    base = db.query(SpatialHotspot).filter(SpatialHotspot.dataset_id == dataset.id)
    corridor_base = db.query(CorridorIntelligence).filter(CorridorIntelligence.dataset_id == dataset.id)
    return SpatialSummary(
        junction_hotspots=_count(base.filter(SpatialHotspot.hotspot_type == "junction")),
        hidden_bottlenecks=_count(base.filter(SpatialHotspot.hotspot_type == "hidden_grid")),
        corridors=_count(corridor_base),
        high_junction_hotspots=_count(base.filter(SpatialHotspot.hotspot_type == "junction", SpatialHotspot.risk_level == "high")),
        high_hidden_bottlenecks=_count(base.filter(SpatialHotspot.hotspot_type == "hidden_grid", SpatialHotspot.risk_level == "high")),
        high_corridors=_count(corridor_base.filter(CorridorIntelligence.risk_level == "high")),
        critical_junction_hotspots=_count(base.filter(SpatialHotspot.hotspot_type == "junction", SpatialHotspot.risk_level == "critical")),
        critical_hidden_bottlenecks=_count(base.filter(SpatialHotspot.hotspot_type == "hidden_grid", SpatialHotspot.risk_level == "critical")),
        top_junction_hotspots=[_top_spatial_item(row) for row in base.filter(SpatialHotspot.hotspot_type == "junction").order_by(SpatialHotspot.baseline_risk_score.desc()).limit(5).all()],
        top_hidden_bottlenecks=[_top_spatial_item(row) for row in base.filter(SpatialHotspot.hotspot_type == "hidden_grid").order_by(SpatialHotspot.baseline_risk_score.desc()).limit(5).all()],
        spatial_method_note=_spatial_note(),
    )


def _prediction_summary(db: Session, run: PredictionRun | None) -> PredictionSummaryReport:
    if run is None:
        return PredictionSummaryReport(
            prediction_method_note=_prediction_note(),
        )
    top = (
        db.query(HotspotPrediction)
        .filter(HotspotPrediction.run_id == run.id)
        .order_by(HotspotPrediction.rank_overall.asc().nullslast(), HotspotPrediction.pics_f_score.desc())
        .first()
    )
    top_hidden = (
        db.query(HotspotPrediction)
        .filter(HotspotPrediction.run_id == run.id, HotspotPrediction.hotspot_type == "hidden_grid")
        .order_by(HotspotPrediction.rank_within_type.asc().nullslast(), HotspotPrediction.pics_f_score.desc())
        .first()
    )
    backtest = db.query(PredictionBacktest).filter(PredictionBacktest.run_id == run.id).order_by(PredictionBacktest.created_at.desc()).first()
    return PredictionSummaryReport(
        prediction_run_id=run.id,
        prediction_date=run.prediction_date,
        status=run.status,
        total_predictions=run.predictions_count,
        risk_counts={
            "low": run.low_risk_count,
            "moderate": run.moderate_risk_count,
            "high": run.high_risk_count,
            "critical": run.critical_risk_count,
        },
        low_count=run.low_risk_count,
        moderate_count=run.moderate_risk_count,
        high_count=run.high_risk_count,
        critical_count=run.critical_risk_count,
        average_pics_f=run.avg_pics_f_score,
        average_confidence=run.avg_confidence_score,
        top_prediction=_prediction_top_item(top) if top else None,
        top_hidden_prediction=_prediction_top_item(top_hidden) if top_hidden else None,
        backtest_metrics=_backtest_dict(backtest) if backtest else None,
        prediction_method_note=_prediction_note(),
    )


def _enforcement_summary(run: EnforcementPlanRun | None) -> EnforcementSummaryReport | None:
    if run is None:
        return None
    priority_counts = {
        "urgent_priority": run.urgent_priority_items,
        "high_priority": run.high_priority_items,
        "priority_watch": run.priority_watch_items,
        "monitor": run.monitor_items,
    }
    return EnforcementSummaryReport(
        plan_run_id=run.id,
        plan_date=run.plan_date,
        planning_mode=run.planning_mode,
        planner_version=run.planner_version,
        config_hash_short=run.config_hash[:8],
        status=run.status,
        selected_items=run.total_selected_items,
        planning_units=run.planning_units_created,
        hidden_grid_items=run.hidden_grid_items,
        junction_items=run.junction_items,
        priority_counts=priority_counts,
        average_eps=run.average_eps,
        average_pics_f=run.average_pics_f,
        average_confidence=run.average_confidence,
        predicted_records_covered=run.predicted_records_covered,
        top_station=run.top_police_station,
        top_time_window=run.top_time_window_label,
        capacity_note=(
            f"The plan selected {run.total_selected_items} zones out of a maximum capacity of {run.effective_max_items} "
            "because only the strongest strict station-and-time-window groups were retained."
        ),
        is_global_default_plan=is_global_default_plan(run),
        is_custom_plan=is_custom_plan(run),
    )


def _planning_units(db: Session, run: EnforcementPlanRun | None) -> list[ReportPlanningUnit]:
    if run is None:
        return []
    items_by_unit: dict[UUID, list[EnforcementPlanItem]] = defaultdict(list)
    for item in db.query(EnforcementPlanItem).filter(EnforcementPlanItem.plan_run_id == run.id).all():
        if item.plan_unit_id:
            items_by_unit[item.plan_unit_id].append(item)
    units = (
        db.query(EnforcementPlanUnit)
        .filter(EnforcementPlanUnit.plan_run_id == run.id)
        .order_by(EnforcementPlanUnit.unit_number.asc())
        .all()
    )
    result = []
    for unit in units:
        unit_items = items_by_unit.get(unit.id, [])
        consistent = all(
            item.police_station == unit.police_station and item.recommended_time_window == unit.recommended_time_window
            for item in unit_items
        )
        result.append(
            ReportPlanningUnit(
                id=unit.id,
                unit_number=unit.unit_number,
                unit_label=unit.unit_label,
                police_station=unit.police_station,
                recommended_time_window=unit.recommended_time_window,
                recommended_time_window_label=unit.recommended_time_window_label,
                item_count=unit.item_count,
                hidden_grid_items=sum(1 for item in unit_items if item.hotspot_type == "hidden_grid"),
                junction_items=sum(1 for item in unit_items if item.hotspot_type == "junction"),
                average_eps=unit.average_eps,
                average_pics_f=unit.average_pics_f,
                average_confidence=unit.average_confidence,
                predicted_records_covered=unit.predicted_records_covered,
                top_zone_names=unit.top_zone_names or [],
                unit_consistency="Station-Time Window Consistent" if consistent else "Station-Time Window Mismatch",
            )
        )
    return result


def _top_priority_items(db: Session, run: EnforcementPlanRun | None, limit: int) -> list[ReportPriorityItem]:
    if run is None:
        return []
    rows = (
        db.query(EnforcementPlanItem, EnforcementPlanUnit)
        .outerjoin(EnforcementPlanUnit, EnforcementPlanItem.plan_unit_id == EnforcementPlanUnit.id)
        .filter(EnforcementPlanItem.plan_run_id == run.id)
        .order_by(EnforcementPlanItem.sequence_order.asc().nullslast(), EnforcementPlanItem.eps_score.desc())
        .limit(limit)
        .all()
    )
    return [_priority_item(item, unit) for item, unit in rows]


def _hidden_summary(run: EnforcementPlanRun | None, items: list[ReportPriorityItem]) -> HiddenBottleneckReportSummary:
    hidden_items = [item for item in items if item.is_hidden_bottleneck]
    total = run.total_selected_items if run else 0
    return HiddenBottleneckReportSummary(
        selected_hidden_bottlenecks=len(hidden_items) if run else 0,
        selected_hidden_share=(len(hidden_items) / total if total else 0),
        top_hidden_items=hidden_items[:10],
        why_hidden_bottlenecks_matter=(
            "Hidden Bottlenecks surface non-junction parking pressure zones that may not appear in named junction-only reviews."
        ),
    )


def _executive_summary(
    dataset: DatasetSummary,
    spatial: SpatialSummary,
    prediction: PredictionSummaryReport,
    enforcement: EnforcementSummaryReport | None,
) -> ExecutiveSummary:
    selected = enforcement.selected_items if enforcement else 0
    units = enforcement.planning_units if enforcement else 0
    top_station = enforcement.top_station if enforcement else None
    top_window = enforcement.top_time_window if enforcement else None
    if enforcement:
        summary = (
            "CurbFlow AI analyzed historical parking enforcement records to identify parking-induced congestion risk, "
            "discover hidden bottlenecks, forecast next-operational-day risk using PICS-F, and generate an EPS-based "
            f"decision-support plan. For the selected plan date, the system recommends {selected} priority zones "
            f"grouped into {units} station-aware planning units."
        )
        if top_station and top_window:
            summary += f" The top operational focus is {top_station} during {top_window}."
    else:
        summary = (
            "CurbFlow AI has enough information to summarize data, spatial, and prediction intelligence. "
            "Generate a completed enforcement plan to finish the full evaluation report."
        )
    findings = [
        f"{(dataset.cleaned_rows or 0):,} cleaned enforcement records were prepared for analysis.",
        f"{spatial.hidden_bottlenecks:,} hidden bottlenecks were discovered beyond named junctions.",
        f"{(prediction.total_predictions or 0):,} prediction zones were scored using PICS-F.",
    ]
    if enforcement:
        findings.extend(
            [
                f"{enforcement.selected_items:,} enforcement priority zones were selected into {enforcement.planning_units:,} planning units.",
                f"{enforcement.hidden_grid_items:,} selected zones are hidden bottlenecks.",
            ]
        )
        if top_station and top_window:
            findings.append(f"The top operational focus is {top_station} during {top_window}.")
    return ExecutiveSummary(
        headline="End-to-end decision-support report for parking-induced congestion risk.",
        summary_text=summary,
        key_findings=findings,
        operational_takeaway=(
            enforcement.capacity_note
            if enforcement
            else "Prediction reporting is available, but an enforcement plan is required for final priority-zone sequencing."
        ),
    )


def _priority_item(item: EnforcementPlanItem, unit: EnforcementPlanUnit | None) -> ReportPriorityItem:
    return ReportPriorityItem(
        id=item.id,
        rank_overall=item.rank_overall,
        unit_number=unit.unit_number if unit else None,
        unit_label=unit.unit_label if unit else None,
        rank_within_unit=item.rank_within_unit,
        sequence_order=item.sequence_order,
        display_name=item.display_name,
        hotspot_type=item.hotspot_type,
        is_hidden_bottleneck=item.hotspot_type == "hidden_grid",
        police_station=item.police_station,
        recommended_time_window=item.recommended_time_window,
        recommended_time_window_label=item.recommended_time_window_label,
        priority_level=item.priority_level,
        eps_score=item.eps_score,
        pics_f_score=item.pics_f_score,
        confidence_score=item.confidence_score,
        predicted_record_count=item.predicted_record_count,
        action_type=item.action_type,
        action_label=item.action_label,
        recommendation_text=item.recommendation_text,
        reason_text=item.reason_text,
        latitude=item.latitude,
        longitude=item.longitude,
        prediction_id=item.prediction_id,
        spatial_hotspot_id=item.spatial_hotspot_id,
        plan_item_id=item.id,
    )


def _prediction_top_item(row: HotspotPrediction) -> PredictionTopItem:
    return PredictionTopItem(
        display_name=row.display_name,
        hotspot_type=row.hotspot_type,
        predicted_risk_level=row.predicted_risk_level,
        pics_f_score=row.pics_f_score,
        confidence_score=row.confidence_score,
        predicted_record_count=row.predicted_record_count,
        police_station=row.police_station,
        recommended_time_window_label=row.top_peak_window_label,
    )


def _top_spatial_item(row: SpatialHotspot) -> TopSpatialItem:
    return TopSpatialItem(
        display_name=row.display_name,
        hotspot_type=row.hotspot_type,
        risk_score=row.baseline_risk_score,
        risk_level=row.risk_level,
        record_count=row.total_records,
        police_station=row.police_station,
        latitude=row.latitude,
        longitude=row.longitude,
    )


def _backtest_dict(row: PredictionBacktest) -> dict[str, Any]:
    return {
        "mae": row.mae,
        "rmse": row.rmse,
        "precision_at_10": row.precision_at_10,
        "precision_at_25": row.precision_at_25,
        "precision_at_50": row.precision_at_50,
        "validation_days": row.validation_days,
        "evaluation_start_date": row.evaluation_start_date,
        "evaluation_end_date": row.evaluation_end_date,
    }


def _methodology() -> list[MethodologySection]:
    return [
        MethodologySection(
            title="Data Processing",
            description="CSV rows are cleaned, normalized, profiled, and retained with transparent quality flags.",
            inputs=["Uploaded enforcement CSV", "Phase 2 normalization rules"],
            outputs=["Cleaned records", "Exploded violation rows", "Quality issue summaries"],
        ),
        MethodologySection(
            title="Spatial Intelligence",
            description="Observed records are aggregated into named junction hotspots, hidden grid bottlenecks, and corridors.",
            inputs=["Cleaned coordinates", "Junction/location text", "Police station context"],
            outputs=["Historical baseline risk", "Hidden bottleneck discovery", "Map-ready spatial layers"],
        ),
        MethodologySection(
            title="Prediction Intelligence",
            description="PICS-F forecasts next operational day parking-induced congestion risk from historical activity and trends.",
            inputs=["Daily hotspot features", "Peak-window history", "Baseline spatial risk"],
            outputs=["Prediction zones", "PICS-F scores", "Confidence and backtest metrics"],
        ),
        MethodologySection(
            title="Enforcement Priority Planning",
            description="EPS converts forecasts into station-aware planning units and suggested priority-zone sequences.",
            inputs=["Completed PICS-F predictions", "Planner configuration", "Capacity limits"],
            outputs=["Priority zones", "Planning units", "Exportable decision-support plan"],
        ),
    ]


def _limitations() -> list[str]:
    return [
        "This is a decision-support report, not an automatic dispatch or legal enforcement order.",
        "Predictions use historical enforcement data and may underrepresent unobserved parking behavior.",
        "Dynamic Mappls maps are not relied on for printed output because browser map printing can vary.",
        "The corrected balanced plan does not force-fill capacity; it retains the strongest strict station-and-time-window groups.",
    ]


def _recommended_actions(report_ready: bool, prediction_run: PredictionRun | None, plan_run: EnforcementPlanRun | None) -> list[str]:
    if report_ready and plan_run:
        return [
            "Review the recommended Planning Units before field use.",
            "Use the Mappls enforcement layer to inspect selected priority zones spatially.",
            "Export the plan CSV for operational discussion and retain the JSON report for traceability.",
        ]
    if prediction_run:
        return [
            "Generate a Phase 5 enforcement plan to complete the evaluation report.",
            "Review high-risk PICS-F zones and hidden bottlenecks before selecting a planning mode.",
        ]
    return [
        "Complete Phase 4 predictions before using the evaluation report for demo review.",
        "Confirm Phase 2 processing and Phase 3 spatial intelligence are complete for the selected dataset.",
    ]


def _lineage(dataset: Dataset | None, prediction_run: PredictionRun | None, plan_run: EnforcementPlanRun | None) -> ReportDataLineage:
    return ReportDataLineage(
        dataset_id=dataset.id if dataset else None,
        prediction_run_id=prediction_run.id if prediction_run else None,
        plan_run_id=plan_run.id if plan_run else None,
        source_tables=[
            "datasets",
            "dataset_processing_summaries",
            "data_quality_issues",
            "spatial_hotspots",
            "corridor_intelligence",
            "prediction_runs",
            "hotspot_predictions",
            "prediction_backtests",
            "enforcement_plan_runs",
            "enforcement_plan_units",
            "enforcement_plan_items",
        ],
        privacy_note="Report exports do not include raw vehicle numbers, device IDs, created_by IDs, Mappls keys, or database connection strings.",
    )


def _quality_notes() -> list[str]:
    return [
        "All valid coordinate rows were preserved for spatial analysis.",
        "Records with quality issues were flagged instead of silently removed.",
        "Data quality issues are used for transparency and confidence interpretation.",
    ]


def _spatial_note() -> str:
    return "Spatial intelligence includes named junction hotspot detection and hidden grid-based bottleneck discovery to surface non-junction parking pressure zones."


def _prediction_note() -> str:
    return "PICS-F is a future parking-induced congestion risk score based on historical activity, recent trends, peak-window patterns, baseline spatial risk, severity, hidden visibility, and prediction confidence."


def _count(query) -> int:
    return int(query.count() or 0)
