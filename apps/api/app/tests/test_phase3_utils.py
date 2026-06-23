from app.config import get_settings
from app.services.map_layer_service import _normalized_risk_levels
from app.services.mappls_config_service import MapplsConfigService
from app.utils.corridor_extractor import extract_corridor_name
from app.utils.geojson_utils import feature_collection, point_feature, polygon_feature
from app.utils.risk_scoring import calculate_baseline_score, calculate_percentile_scores, risk_level_from_score
from app.utils.spatial_grid import grid_origin, make_grid_id, make_grid_polygon_coordinates


def test_grid_id_and_polygon_are_stable() -> None:
    assert grid_origin(12.97168, 77.59466) == (12.971, 77.594)
    assert make_grid_id(12.97168, 77.59466) == "12.971_77.594"
    polygon = make_grid_polygon_coordinates(12.971, 77.594)
    assert polygon[0] == [77.594, 12.971]
    assert polygon[-1] == polygon[0]
    assert len(polygon) == 5


def test_baseline_risk_scoring_and_levels() -> None:
    rows = [
        {"hotspot_key": "a", "total_records": 10},
        {"hotspot_key": "b", "total_records": 20},
        {"hotspot_key": "c", "total_records": 30},
    ]
    assert calculate_percentile_scores(rows, "total_records") == {"a": 0.0, "b": 0.5, "c": 1.0}

    metrics = {
        "volume_score": 1,
        "active_days": 10,
        "avg_violation_severity": 2.8,
        "avg_vehicle_obstruction": 4.5,
        "morning_peak_records": 100,
        "multi_violation_records": 100,
        "repeat_vehicle_count": 100,
        "avg_evidence_confidence": 1,
        "total_records": 100,
    }
    score, breakdown = calculate_baseline_score(metrics, "hidden_grid", total_dataset_days=10)
    assert score == 100
    assert breakdown["hidden_grid_bonus"] == 5
    assert risk_level_from_score(30) == "low"
    assert risk_level_from_score(55) == "moderate"
    assert risk_level_from_score(75) == "high"
    assert risk_level_from_score(76) == "critical"


def test_geojson_feature_builders() -> None:
    point = point_feature("point-1", 77.5946, 12.9716, {"risk": "high"})
    polygon = polygon_feature("grid-1", make_grid_polygon_coordinates(12.971, 77.594), {"risk": "critical"})
    collection = feature_collection([point, polygon, None])

    assert collection["type"] == "FeatureCollection"
    assert len(collection["features"]) == 2
    assert collection["features"][0]["geometry"]["type"] == "Point"
    assert collection["features"][1]["geometry"]["type"] == "Polygon"


def test_corridor_extraction() -> None:
    assert extract_corridor_name("Outer Ring Road near Bellandur") == "outer_ring_road"
    assert extract_corridor_name("No matching landmark") == "unknown_corridor"


def test_mappls_static_key_config(monkeypatch) -> None:
    monkeypatch.setenv("MAPPLS_STATIC_KEY", "test-static-key")
    monkeypatch.setenv("MAPPLS_WEB_SDK_VERSION", "3.0")
    monkeypatch.setenv("MAPPLS_MAP_LAYER", "vector")
    get_settings.cache_clear()
    try:
        config = MapplsConfigService().map_config()
        token = MapplsConfigService().deprecated_token_response()
        assert config.configured is True
        assert config.staticKeyAvailable is True
        assert config.sdkVersion == "3.0"
        assert "test-static-key" not in config.model_dump_json()
        assert token.deprecated is True
        assert token.access_token is None
    finally:
        get_settings.cache_clear()


def test_map_layer_risk_level_normalization() -> None:
    assert _normalized_risk_levels(risk_levels="high,critical", risk_level="low") == ["high", "critical"]
    assert _normalized_risk_levels(risk_level="critical") == ["critical"]
    assert _normalized_risk_levels() is None


def test_map_layer_risk_level_rejects_invalid_values() -> None:
    try:
        _normalized_risk_levels(risk_levels="high,blocked")
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
        assert "Invalid risk level" in getattr(exc, "detail", "")
    else:
        raise AssertionError("Expected invalid risk level to raise an HTTP 400 error.")
