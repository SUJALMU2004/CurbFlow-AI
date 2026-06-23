from datetime import date
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import pytest
from fastapi import HTTPException

from app.api.routes import enforcement_planner, maps, overview
from app.services.enforcement_assignment_service import create_planning_units
from app.services.enforcement_priority_service import calculate_enforcement_priority
from app.services.enforcement_selection_service import select_plan_candidates
from app.utils.enforcement_math import (
    canonical_planner_config,
    config_hash,
    priority_label_from_level,
    priority_level_from_eps,
)


def _prediction(**overrides):
    base = {
        "id": UUID("00000000-0000-0000-0000-000000000001"),
        "hotspot_type": "hidden_grid",
        "display_name": "Hidden Grid near Test Road",
        "police_station": "Test Station",
        "pics_f_score": 78.0,
        "predicted_record_count": 4.0,
        "confidence_score": 60.0,
        "baseline_risk_score": 70.0,
        "top_peak_window_probability": 0.7,
        "top_peak_window": "morning_peak",
        "top_peak_window_label": "Morning Peak, 08-11",
        "predicted_peak_windows": [
            {"window": "morning_peak", "label": "Morning Peak, 08-11", "probability": 0.7},
            {"window": "evening", "label": "Evening, 16-19", "probability": 0.2},
        ],
        "score_breakdown": {"evidence_component": 0.55},
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def test_0006_down_revision_uses_actual_phase4_head() -> None:
    migration = Path("alembic/versions/0006_enforcement_planner.py").read_text()
    assert 'revision: str = "0006_enforcement_planner"' in migration
    assert 'down_revision: Union[str, None] = "0005_prediction"' in migration


def test_config_hash_is_canonical_and_excludes_force() -> None:
    first = {
        "prediction_run_id": "run-1",
        "planning_mode": "balanced",
        "risk_levels": ["critical", "high"],
        "max_items": 50,
        "planning_units": 6,
        "max_items_per_unit": 8,
        "include_hidden_bottlenecks": True,
        "hidden_min_share": 0.3,
        "min_confidence_score": 0,
        "police_station": None,
        "time_windows": ["evening", "morning_peak"],
        "allow_moderate_fallback": False,
        "force": True,
    }
    second = {**first, "risk_levels": ["high", "critical"], "time_windows": ["morning_peak", "evening"], "force": False}
    assert canonical_planner_config(first) == canonical_planner_config(second)
    assert config_hash(first) == config_hash(second)


def test_eps_formula_and_priority_labels() -> None:
    prediction = _prediction()
    result = calculate_enforcement_priority(prediction, [1, 2, 3, 4], "balanced")
    assert result["eps_score"] > 60
    assert result["priority_level"] == priority_level_from_eps(result["eps_score"])
    assert priority_label_from_level("high_priority") == "High Priority"
    assert result["recommended_time_window"] == "morning_peak"
    assert result["secondary_time_window"] == "evening"
    assert result["action_type"] == "hidden_bottleneck_inspection"


def test_low_confidence_uses_validation_action() -> None:
    prediction = _prediction(confidence_score=35.0)
    result = calculate_enforcement_priority(prediction, [4], "balanced")
    assert result["action_type"] == "confidence_validation"
    assert "Validate current conditions" in result["recommendation_text"]


def test_selection_uses_effective_capacity_and_hidden_target_cap() -> None:
    hidden = [
        {"prediction": _prediction(id=UUID(f"00000000-0000-0000-0000-0000000000{i:02d}"), hotspot_type="hidden_grid"), "eps_score": 90 - i}
        for i in range(1, 8)
    ]
    junction = [
        {"prediction": _prediction(id=UUID(f"00000000-0000-0000-0000-0000000001{i:02d}"), hotspot_type="junction"), "eps_score": 80 - i}
        for i in range(1, 10)
    ]
    selected = select_plan_candidates(hidden + junction, effective_max_items=10, hidden_min_share=0.3, include_hidden_bottlenecks=True, cap_hidden_to_target=True)
    assert len(selected) == 10
    assert sum(1 for item in selected if item["prediction"].hotspot_type == "hidden_grid") == 3


def test_fewer_than_capacity_candidates_do_not_fail() -> None:
    candidates = [
        {"prediction": _prediction(id=UUID("00000000-0000-0000-0000-000000000111"), hotspot_type="junction"), "eps_score": 70},
        {"prediction": _prediction(id=UUID("00000000-0000-0000-0000-000000000112"), hotspot_type="hidden_grid"), "eps_score": 69},
    ]
    selected = select_plan_candidates(candidates, effective_max_items=10, hidden_min_share=0.3, include_hidden_bottlenecks=True, cap_hidden_to_target=True)
    assert len(selected) == 2


def _candidate(
    *,
    index: int,
    station: str | None,
    window: str,
    window_label: str,
    eps_score: float,
    display_name: str | None = None,
):
    return {
        "prediction": _prediction(
            id=UUID(f"00000000-0000-0000-0000-0000000002{index:02d}"),
            police_station=station,
            display_name=display_name or f"Zone {index}",
            pics_f_score=70 + index,
            predicted_record_count=10 + index,
            confidence_score=60 + index,
        ),
        "eps_score": eps_score,
        "recommended_time_window": window,
        "recommended_time_window_label": window_label,
    }


def test_assignment_groups_units_by_station_and_time_window() -> None:
    candidates = [
        _candidate(index=1, station="Station A", window="morning_peak", window_label="Morning Peak", eps_score=99),
        _candidate(index=2, station="Station A", window="morning_peak", window_label="Morning Peak", eps_score=95),
        _candidate(index=3, station="Station A", window="morning_peak", window_label="Morning Peak", eps_score=10),
        _candidate(index=4, station="Station B", window="evening", window_label="Evening", eps_score=94),
        _candidate(index=5, station="Station B", window="evening", window_label="Evening", eps_score=93),
        _candidate(index=6, station="Station C", window="early_morning", window_label="Early Morning", eps_score=92),
        _candidate(index=7, station="Station C", window="early_morning", window_label="Early Morning", eps_score=91),
    ]

    units, final_items = create_planning_units(candidates, planning_units=3, max_items_per_unit=2)

    assert len(units) == 3
    assert len(final_items) == 6
    assert all(unit["item_count"] <= 2 for unit in units)
    for unit in units:
        for item in unit["items"]:
            assert item["police_station"] == unit["police_station"]
            assert item["recommended_time_window"] == unit["recommended_time_window"]
    assert [item["sequence_order"] for item in final_items] == list(range(1, 7))
    assert all(item["rank_within_unit"] in {1, 2} for item in final_items)


def test_assignment_normalizes_missing_station_and_time_window() -> None:
    candidates = [
        _candidate(index=8, station="", window="", window_label="", eps_score=88),
    ]

    units, final_items = create_planning_units(candidates, planning_units=1, max_items_per_unit=8)

    assert units[0]["police_station"] == "Unassigned Station"
    assert units[0]["recommended_time_window"] == "morning_peak"
    assert units[0]["recommended_time_window_label"] == "Morning Peak"
    assert final_items[0]["police_station"] == "Unassigned Station"
    assert final_items[0]["recommended_time_window"] == "morning_peak"


class _FakeQuery:
    def __init__(self, *, first_value=None, scalar_value=None):
        self.first_value = first_value
        self.scalar_value = scalar_value
        self.limit_value = None

    def filter(self, *args, **kwargs):
        return self

    def order_by(self, *args, **kwargs):
        return self

    def limit(self, value):
        self.limit_value = value
        return self

    def first(self):
        return self.first_value

    def scalar(self):
        if self.limit_value != 1:
            raise RuntimeError("top prediction query must be limited before scalar()")
        return self.scalar_value


class _FakeOverviewDb:
    def __init__(self):
        self.query_count = 0

    def query(self, *args, **kwargs):
        self.query_count += 1
        if self.query_count == 1:
            return _FakeQuery(
                first_value=SimpleNamespace(
                    id=UUID("00000000-0000-0000-0000-000000000301"),
                    status="completed",
                    prediction_date=date(2024, 4, 9),
                    high_risk_count=3,
                    critical_risk_count=1,
                    avg_confidence_score=75.5,
                )
            )
        return _FakeQuery(scalar_value="Top Predicted Zone")


def test_overview_prediction_summary_handles_multiple_prediction_rows() -> None:
    summary = overview._prediction_summary(_FakeOverviewDb())

    assert summary["predictions_ready"] is True
    assert summary["prediction_status"] == "completed"
    assert summary["top_predicted_zone"] == "Top Predicted Zone"
    assert summary["predicted_high_risk_zones"] == 3


def test_enforcement_geojson_rejects_risk_levels() -> None:
    with pytest.raises(HTTPException) as exc_info:
        maps.get_enforcement_plan_geojson(risk_levels="bad", db=object())

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "Enforcement plan layer uses priority_levels, not risk_levels."


def test_enforcement_plan_list_validates_planning_mode() -> None:
    with pytest.raises(HTTPException) as exc_info:
        enforcement_planner.enforcement_planner_service.list_enforcement_plans(
            object(),
            planning_mode="bad",
        )

    assert exc_info.value.status_code == 400
    assert "Invalid planning mode" in exc_info.value.detail


def test_enforcement_plan_list_passes_valid_planning_mode(monkeypatch) -> None:
    captured = {}

    def fake_list_enforcement_plans(db, **kwargs):
        captured.update(kwargs)
        return "ok"

    monkeypatch.setattr(enforcement_planner.enforcement_planner_service, "list_enforcement_plans", fake_list_enforcement_plans)

    result = enforcement_planner.list_enforcement_plans(planning_mode="balanced", db=object())

    assert result == "ok"
    assert captured["planning_mode"] == "balanced"
