from __future__ import annotations

import math


def grid_origin(latitude: float, longitude: float, precision: float = 0.001) -> tuple[float, float]:
    grid_lat = math.floor(latitude / precision) * precision
    grid_lon = math.floor(longitude / precision) * precision
    return round(grid_lat, 6), round(grid_lon, 6)


def make_grid_id(latitude: float, longitude: float, precision: float = 0.001) -> str:
    grid_lat, grid_lon = grid_origin(latitude, longitude, precision)
    return f"{grid_lat:.3f}_{grid_lon:.3f}"


def make_grid_polygon_coordinates(grid_lat: float, grid_lon: float, precision: float = 0.001) -> list[list[float]]:
    min_lat = grid_lat
    max_lat = grid_lat + precision
    min_lon = grid_lon
    max_lon = grid_lon + precision
    return [
        [round(min_lon, 6), round(min_lat, 6)],
        [round(max_lon, 6), round(min_lat, 6)],
        [round(max_lon, 6), round(max_lat, 6)],
        [round(min_lon, 6), round(max_lat, 6)],
        [round(min_lon, 6), round(min_lat, 6)],
    ]


def make_grid_polygon_wkt(grid_lat: float, grid_lon: float, precision: float = 0.001) -> str:
    coordinates = make_grid_polygon_coordinates(grid_lat, grid_lon, precision)
    points = ", ".join(f"{lon} {lat}" for lon, lat in coordinates)
    return f"POLYGON(({points}))"
