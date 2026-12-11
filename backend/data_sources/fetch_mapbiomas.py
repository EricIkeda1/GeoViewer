"""Baixa estatísticas oficiais de urbanização de Ibiporã via Google Earth Engine.

Fonte temática: MapBiomas Collection 11, Cobertura 30 m.
Referência urbana: classe 24.
Limite municipal: malha municipal do IBGE, obtida via geobr.

A autenticação do Earth Engine é feita pela conta do usuário. Este script não
usa scraping nem fontes cartográficas não oficiais como referência temática.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import ee
import geobr
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = ROOT / "data" / "processed" / "mapbiomas_ibipora_urban_area.csv"
DEFAULT_METADATA = ROOT / "data" / "processed" / "mapbiomas_ibipora_metadata.json"
ASSET_ID = (
    "projects/mapbiomas-public/assets/brazil/lulc/"
    "collection11/mapbiomas_brazil_collection11_coverage_v3"
)
MAPBIOMAS_URL = (
    "https://brasil.mapbiomas.org/iniciativas-e-produtos/"
    "cobertura-e-uso-da-terra/areas-urbanizadas/urbanizacao-anual/"
)
IBGE_URL = "https://www.ibge.gov.br/geociencias/organizacao-do-territorio.html"
MUNICIPALITY_CODE = 4110001  # Ibiporã - PR
URBAN_CLASS = 24


def initialize_earth_engine(project: str) -> None:
    try:
        ee.Initialize(project=project)
    except Exception:
        print("Autenticação necessária. Uma janela ou instrução de autenticação será exibida.")
        ee.Authenticate()
        ee.Initialize(project=project)


def municipality_geometry():
    municipalities = geobr.read_municipality(
        code_muni=MUNICIPALITY_CODE,
        year=2022,
        simplified=True,
    )
    if municipalities.empty:
        raise RuntimeError("O IBGE/geobr não retornou o limite municipal de Ibiporã.")
    municipality = municipalities.to_crs("EPSG:4326")
    geojson = json.loads(municipality.to_json())
    return ee.Geometry(geojson["features"][0]["geometry"])


def fetch_yearly_urban_area(region, start_year: int, end_year: int) -> list[dict]:
    collection = ee.Image(ASSET_ID)
    records = []

    for year in range(start_year, end_year + 1):
        band_name = f"classification_{year}"
        classification = collection.select(band_name)
        urban_mask = classification.eq(URBAN_CLASS)
        urban_hectares = (
            ee.Image.pixelArea()
            .divide(10_000)
            .updateMask(urban_mask)
            .rename("urban_hectares")
        )
        result = urban_hectares.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=region,
            scale=30,
            maxPixels=10**13,
            tileScale=4,
        ).get("urban_hectares").getInfo()

        records.append(
            {
                "year": year,
                "urban_area_ha": round(float(result or 0), 4),
                "source": "MapBiomas Collection 11",
                "class_id": URBAN_CLASS,
                "resolution_m": 30,
            }
        )
        print(f"{year}: {records[-1]['urban_area_ha']:.2f} hectares")

    return records


def start_raster_exports(region, start_year: int, end_year: int, drive_folder: str) -> None:
    collection = ee.Image(ASSET_ID)
    for year in range(start_year, end_year + 1):
        image = collection.select(f"classification_{year}").clip(region).toInt16()
        task = ee.batch.Export.image.toDrive(
            image=image,
            description=f"MapBiomas_Ibipora_{year}",
            folder=drive_folder,
            fileNamePrefix=f"mapbiomas_ibipora_{year}",
            region=region,
            scale=30,
            maxPixels=10**13,
            fileFormat="GeoTIFF",
        )
        task.start()
        print(f"Exportação iniciada: {year} | tarefa: {task.id}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Obtém a série oficial de área urbanizada de Ibiporã."
    )
    parser.add_argument(
        "--ee-project",
        default=None,
        help="ID do projeto Google Cloud. Se omitido, usa EE_PROJECT_ID do arquivo .env.",
    )
    parser.add_argument("--start-year", type=int, default=1985)
    parser.add_argument("--end-year", type=int, default=2025)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--export-rasters",
        action="store_true",
        help="Inicia também a exportação dos rasters anuais para o Google Drive.",
    )
    parser.add_argument("--drive-folder", default="GeoViewer_MapBiomas")
    args = parser.parse_args()

    ee_project = args.ee_project or __import__("os").getenv("EE_PROJECT_ID")
    if not ee_project:
        parser.error(
            "Informe --ee-project ou configure EE_PROJECT_ID no arquivo backend/.env. "
            "Use backend/.env.example como modelo."
        )

    if not (1985 <= args.start_year <= args.end_year <= 2025):
        parser.error("O intervalo deve estar entre 1985 e 2025, com início <= fim.")

    initialize_earth_engine(ee_project)
    region = municipality_geometry()
    records = fetch_yearly_urban_area(region, args.start_year, args.end_year)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    import pandas as pd

    pd.DataFrame(records).to_csv(args.output, index=False, encoding="utf-8-sig")
    metadata = {
        "municipality": "Ibiporã",
        "state": "PR",
        "ibge_municipality_code": MUNICIPALITY_CODE,
        "period": [args.start_year, args.end_year],
        "thematic_source": "MapBiomas Collection 11 - Coverage 30m",
        "mapbiomas_asset": ASSET_ID,
        "mapbiomas_product_url": MAPBIOMAS_URL,
        "urban_class_id": URBAN_CLASS,
        "spatial_resolution_m": 30,
        "boundary_source": "IBGE municipal mesh 2022 via geobr",
        "boundary_source_url": IBGE_URL,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "output_file": str(args.output),
        "note": (
            "A série de área municipal serve para análise histórica e conferência. "
            "O treinamento por célula exige os rasters anuais, que podem ser exportados "
            "com --export-rasters. Não interpretar a série agregada como dataset de ML."
        ),
    }
    DEFAULT_METADATA.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_METADATA.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    if args.export_rasters:
        start_raster_exports(region, args.start_year, args.end_year, args.drive_folder)

    print(f"\nCSV salvo em: {args.output}")
    print(f"Metadados salvos em: {DEFAULT_METADATA}")


if __name__ == "__main__":
    main()
