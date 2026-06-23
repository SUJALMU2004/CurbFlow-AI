from types import SimpleNamespace
from uuid import UUID

import pytest
from fastapi import HTTPException

from app.services import report_context_service
from app.services.report_export_service import PLAN_CSV_HEADERS


PREDICTION_RUN_ID = UUID("28d894a2-9d13-4079-971d-f4bbd08dab72")
EXPECTED_DEFAULT_HASH = "4626f85c9770bcad391e633fc070b7107851fe2c2fd16bd7b4fe8f001f6111b7"


def _plan(**overrides):
    base = {
        "status": "completed",
        "prediction_run_id": PREDICTION_RUN_ID,
        "planning_mode": "balanced",
        "config_hash": EXPECTED_DEFAULT_HASH,
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def test_global_default_hash_uses_phase5_config_hash() -> None:
    assert report_context_service.global_default_config_hash(PREDICTION_RUN_ID) == EXPECTED_DEFAULT_HASH


def test_global_default_and_custom_plan_classification() -> None:
    default_plan = _plan()
    station_filtered_balanced = _plan(config_hash="different-hash")

    assert report_context_service.is_global_default_plan(default_plan) is True
    assert report_context_service.is_custom_plan(default_plan) is False
    assert report_context_service.is_balanced_plan(station_filtered_balanced) is True
    assert report_context_service.is_global_default_plan(station_filtered_balanced) is False
    assert report_context_service.is_custom_plan(station_filtered_balanced) is True


class _ExplicitDb:
    def __init__(self, entity):
        self.entity = entity

    def execute(self, *_args, **_kwargs):
        return None

    def get(self, _model, _identifier):
        return self.entity


def test_explicit_incomplete_plan_is_rejected() -> None:
    with pytest.raises(HTTPException) as exc_info:
        report_context_service.resolve_report_context(
            _ExplicitDb(_plan(status="running")),
            plan_run_id=UUID("00000000-0000-0000-0000-000000000001"),
        )

    assert exc_info.value.status_code == 400
    assert "not completed" in exc_info.value.detail


def test_explicit_incomplete_prediction_is_rejected() -> None:
    with pytest.raises(HTTPException) as exc_info:
        report_context_service.resolve_report_context(
            _ExplicitDb(SimpleNamespace(status="failed")),
            prediction_run_id=UUID("00000000-0000-0000-0000-000000000002"),
        )

    assert exc_info.value.status_code == 400
    assert "not completed" in exc_info.value.detail


def test_plan_csv_headers_include_only_approved_identifiers() -> None:
    allowed_ids = {"prediction_id", "spatial_hotspot_id", "plan_item_id"}
    prohibited = {"vehicle_number", "device_id", "created_by_id", "raw_record_id", "user_id", "mappls_key", "database_url"}

    assert allowed_ids.issubset(set(PLAN_CSV_HEADERS))
    assert prohibited.isdisjoint(set(PLAN_CSV_HEADERS))
