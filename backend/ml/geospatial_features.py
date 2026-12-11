"""Shared spatial feature extraction for the GeoViewer urban-growth model."""
from __future__ import annotations

from pathlib import Path
import sys

import geopandas as gpd
import pandas as pd
from shapely.geometry import box

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BOUNDARY_PATH = PROJECT_ROOT / "frontend" / "public" / "data" / "ibipora.geojson"
URBAN_DIR = PROJECT_ROOT / "frontend" / "public" / "data" / "urban"
WATER_DIR = PROJECT_ROOT / "frontend" / "public" / "data" / "water"
METRIC_CRS = "EPSG:31982"
GRID_SIZE_M = 250


def read_layer(path: Path, target_crs: str = METRIC_CRS) -> gpd.GeoDataFrame:
    if not path.is_file():
        raise FileNotFoundError(f"Camada não encontrada: {path}")
    layer = gpd.read_file(path)
    if layer.empty:
        raise ValueError(f"Camada sem feições: {path}")
    if layer.crs is None:
        layer = layer.set_crs("EPSG:4326")
    return layer.to_crs(target_crs)


def build_grid(grid_size_m: int = GRID_SIZE_M) -> gpd.GeoDataFrame:
    if BOUNDARY_PATH.is_file():
        boundary = read_layer(BOUNDARY_PATH)
    else:
        backend_path = PROJECT_ROOT / "backend"
        if str(backend_path) not in sys.path:
            sys.path.insert(0, str(backend_path))
        from data_sources.ibge_boundary import load_ibge_municipality
        boundary = load_ibge_municipality().to_crs(METRIC_CRS)
    municipality = boundary.geometry.union_all()
    minx, miny, maxx, maxy = municipality.bounds
    records = []
    row_index = 0
    y = miny
    while y < maxy:
        x = minx
        col_index = 0
        while x < maxx:
            cell = box(x, y, x + grid_size_m, y + grid_size_m).intersection(municipality)
            if not cell.is_empty and cell.area > 1:
                records.append({
                    "cell_id": f"{row_index}_{col_index}",
                    "spatial_group": f"{row_index // 8}_{col_index // 8}",
                    "row": row_index,
                    "col": col_index,
                    "geometry": cell,
                })
            x += grid_size_m
            col_index += 1
        y += grid_size_m
        row_index += 1
    if not records:
        raise ValueError("Não foi possível criar a grade dentro do limite de Ibiporã.")
    return gpd.GeoDataFrame(records, geometry="geometry", crs=METRIC_CRS)


def _union_for_year(directory: Path, prefix: str, year: int):
    path = directory / f"{prefix}_{year}.geojson"
    if not path.is_file():
        return None
    layer = read_layer(path)
    return layer.geometry.union_all()


def extract_features(
    grid: gpd.GeoDataFrame,
    year: int,
    urban_union,
    water_union=None,
) -> pd.DataFrame:
    """Features use only information available at the beginning of the period."""
    if urban_union is None or urban_union.is_empty:
        raise ValueError(f"Não há geometria urbana válida para {year}.")
    rows = []
    for item in grid.itertuples():
        cell = item.geometry
        area = max(float(cell.area), 1.0)
        urban_intersection = cell.intersection(urban_union)
        urban_fraction = min(float(urban_intersection.area) / area, 1.0)
        neighborhood = cell.buffer(1000)
        neighborhood_area = max(float(neighborhood.area), 1.0)
        neighborhood_urban = neighborhood.intersection(urban_union)
        urban_density_1km = min(float(neighborhood_urban.area) / neighborhood_area, 1.0)
        distance_to_urban = float(cell.centroid.distance(urban_union))
        water_fraction = 0.0
        distance_to_water = 10000.0
        if water_union is not None and not water_union.is_empty:
            water_fraction = min(float(cell.intersection(water_union).area) / area, 1.0)
            distance_to_water = float(cell.centroid.distance(water_union))
        rows.append({
            "cell_id": item.cell_id,
            "spatial_group": item.spatial_group,
            "observation_year": year,
            "urban_fraction": urban_fraction,
            "urban_density_1km": urban_density_1km,
            "distance_to_urban_m": distance_to_urban,
            "water_fraction": water_fraction,
            "distance_to_water_m": distance_to_water,
        })
    return pd.DataFrame(rows)


def features_for_year(grid: gpd.GeoDataFrame, year: int) -> pd.DataFrame:
    urban = _union_for_year(URBAN_DIR, "urban", year)
    water = _union_for_year(WATER_DIR, "water", year)
    if urban is None:
        raise FileNotFoundError(f"urban_{year}.geojson não encontrado em {URBAN_DIR}")
    return extract_features(grid, year, urban, water)


def grid_to_wgs84(grid: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    return grid.to_crs("EPSG:4326")
