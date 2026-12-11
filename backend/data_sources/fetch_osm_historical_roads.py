"""Baixa snapshots anuais da malha viária histórica do OpenStreetMap via ohsome API v2.

A cobertura histórica do OSM começa em 2007-10-08, mas a ausência de uma via
num snapshot significa "não mapeada no OSM naquele momento", não prova de que
a rua ainda não existia.
"""
from __future__ import annotations

import argparse
import json
import os
from io import BytesIO
from pathlib import Path

import geopandas as gpd
import requests
from dotenv import load_dotenv

from ibge_boundary import load_ibge_municipality

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

OHSOME_URL = "https://api.heigit.org/ohsome-api/v2/extraction/features.parquet"
ROAD_FILTER = (
    "type:way and highway=* and geometry:line "
    "and highway!=proposed and highway!=construction and highway!=abandoned"
)
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = ROOT / "frontend" / "public" / "data" / "roads"


def fetch_snapshot(year: int, aoi: list[float], api_key: str) -> gpd.GeoDataFrame:
    response = requests.post(
        OHSOME_URL,
        json={
            "aoi": aoi,
            "filter": ROAD_FILTER,
            "time": f"{year}-01-01",
            "clip": True,
        },
        headers={"Authorization": api_key},
        timeout=300,
    )
    response.raise_for_status()
    if not response.content:
        return gpd.GeoDataFrame(geometry=[], crs="EPSG:4326")
    return gpd.read_parquet(
        BytesIO(response.content),
        to_pandas_kwargs={"maps_as_pydicts": "strict"},
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Obtém snapshots anuais das vias registradas no OpenStreetMap."
    )
    parser.add_argument("--start-year", type=int, default=2008)
    parser.add_argument("--end-year", type=int, default=2025)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--api-key", default=os.getenv("OHSOME_API_KEY"))
    args = parser.parse_args()

    if not args.api_key:
        parser.error(
            "Configure OHSOME_API_KEY em backend/.env. Obtenha uma chave gratuita "
            "em https://docs.ohsome.org/ohsome-api/v2/."
        )
    if not (2008 <= args.start_year <= args.end_year <= 2025):
        parser.error("O intervalo precisa estar entre 2008 e 2025.")

    municipality = load_ibge_municipality().to_crs("EPSG:4326")
    minx, miny, maxx, maxy = municipality.total_bounds
    aoi = [float(minx), float(miny), float(maxx), float(maxy)]
    boundary = municipality.geometry.iloc[0]
    args.output.mkdir(parents=True, exist_ok=True)

    for year in range(args.start_year, args.end_year + 1):
        print(f"Consultando ruas registradas no OSM em {year}...")
        roads = fetch_snapshot(year, aoi, args.api_key)
        if roads.crs is None:
            roads = roads.set_crs("EPSG:4326")
        else:
            roads = roads.to_crs("EPSG:4326")
        roads = roads.loc[roads.geometry.notna() & ~roads.geometry.is_empty].copy()
        if not roads.empty:
            roads = gpd.clip(roads, boundary)
            roads = roads.loc[roads.geometry.notna() & ~roads.geometry.is_empty].copy()
            roads["snapshot_year"] = year
            roads["source"] = "OpenStreetMap via ohsome API"
            roads["source_note"] = (
                "Snapshot da base OSM; ausência de via significa ausência de registro, "
                "não comprova inexistência física."
            )
            output = args.output / f"roads_{year}.geojson"
            roads.to_file(output, driver="GeoJSON", encoding="utf-8")
            print(f"  {len(roads)} feições -> {output}")
        else:
            output = args.output / f"roads_{year}.geojson"
            output.write_text(
                json.dumps({"type": "FeatureCollection", "features": []}),
                encoding="utf-8",
            )
            print("  Nenhuma via mapeada nesse snapshot; GeoJSON vazio criado.")

    print(f"\nSnapshots salvos em: {args.output}")
    print("Crédito obrigatório: © OpenStreetMap contributors (ODbL).")


if __name__ == "__main__":
    main()
