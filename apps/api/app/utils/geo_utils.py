from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.utils.normalization import clean_text, is_blank


@dataclass(frozen=True)
class CoordinateResult:
    latitude: float | None
    longitude: float | None
    has_missing: bool
    is_valid_india: bool
    is_within_bengaluru_soft_bounds: bool
    parse_failed: bool


def _to_float(value: Any) -> tuple[float | None, bool]:
    if is_blank(value):
        return None, False
    try:
        return float(str(value).strip()), False
    except (TypeError, ValueError):
        return None, True


def parse_coordinates(latitude: Any, longitude: Any) -> CoordinateResult:
    lat, lat_failed = _to_float(latitude)
    lon, lon_failed = _to_float(longitude)
    missing = lat is None or lon is None
    valid_india = lat is not None and lon is not None and 8 <= lat <= 38 and 68 <= lon <= 98
    soft_bengaluru = lat is not None and lon is not None and 12 <= lat <= 14 and 77 <= lon <= 78.5
    return CoordinateResult(
        latitude=lat,
        longitude=lon,
        has_missing=missing,
        is_valid_india=valid_india,
        is_within_bengaluru_soft_bounds=soft_bengaluru,
        parse_failed=lat_failed or lon_failed,
    )


def location_quality_score(latitude: float | None, longitude: float | None, location_text: Any) -> float:
    has_coordinates = latitude is not None and longitude is not None and 8 <= latitude <= 38 and 68 <= longitude <= 98
    has_location = clean_text(location_text) is not None
    if has_coordinates and has_location:
        return 1.0
    if has_coordinates:
        return 0.8
    if has_location:
        return 0.4
    return 0.0

