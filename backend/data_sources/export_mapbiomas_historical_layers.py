"""Exporta polígonos históricos urbanos e de água do MapBiomas para o Google Drive.

Os arquivos são derivados da classificação anual oficial da Coleção 11 (30 m).
Classe 24 = área urbanizada; classe 33 = rio, lago e oceano.
O resultado não contém ruas vetoriais nem imóveis individuais.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

import ee
from dotenv import load_dotenv

from ibge_boundary import load_ibge_municipality

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

ASSET_ID = (
    "projects/mapbiomas-public/assets/brazil/lulc/"
    "collection11/mapbiomas_brazil_collection11_coverage_v3"
)
LAYERS = {
    "urban": {"class_id": 24, "label": "area_urbanizada"},
    "water": {"class_id": 33, "label": "rios_lagos"},
}


def initialize_earth_engine(project: str) -> None:
    try:
        ee.Initialize(project=project)
    except Exception:
        ee.Authenticate()
        ee.Initialize(project=project)


def export_layer(image: ee.Image, region: ee.Geometry, year: int, layer: str, drive_folder: str) -> str:
    config = LAYERS[layer]
    classified = image.eq(config["class_id"]).selfMask().rename("class_id")
    vectors = classified.reduceToVectors(
        reducer=ee.Reducer.countEvery(),
        geometry=region,
        scale=30,
        geometryType="polygon",
        eightConnected=True,
        labelProperty="class_id",
        maxPixels=10**13,
        tileScale=4,
        geometryInNativeProjection=False,
    ).map(
        lambda feature: feature.set({
            "year": year,
            "layer": layer,
            "class_name": config["label"],
            "source": "MapBiomas Collection 11",
            "class_id": config["class_id"],
            "resolution_m": 30,
        })
    )

    prefix = f"mapbiomas_ibipora_{layer}_{year}"
    task = ee.batch.Export.table.toDrive(
        collection=vectors,
        description=prefix,
        folder=drive_folder,
        fileNamePrefix=prefix,
        fileFormat="GeoJSON",
        selectors=["year", "layer", "class_name", "source", "class_id", "resolution_m"],
    )
    task.start()
    return task.id


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Exporta as camadas anuais urbanas e hidrográficas de Ibiporã."
    )
    parser.add_argument("--ee-project", default=os.getenv("EE_PROJECT_ID"))
    parser.add_argument(
        "--years",
        default="all",
        help="Anos separados por vírgula (ex.: 1985,1995,2005,2015,2025) ou 'all'.",
    )
    parser.add_argument(
        "--layers",
        default="urban,water",
        help="Camadas separadas por vírgula: urban,water.",
    )
    parser.add_argument("--drive-folder", default="GeoViewer_MapBiomas_Historico")
    args = parser.parse_args()

    if not args.ee_project:
        parser.error("Configure EE_PROJECT_ID em backend/.env ou informe --ee-project.")

    years = list(range(1985, 2026)) if args.years.strip().lower() == "all" else [
        int(value.strip()) for value in args.years.split(",") if value.strip()
    ]
    if not years or any(year < 1985 or year > 2025 for year in years):
        parser.error("Os anos devem estar entre 1985 e 2025.")

    layers = [value.strip().lower() for value in args.layers.split(",") if value.strip()]
    if not layers or any(layer not in LAYERS for layer in layers):
        parser.error("Camadas válidas: urban,water.")

    initialize_earth_engine(args.ee_project)
    municipality = load_ibge_municipality()
    region = ee.Geometry(municipality.geometry.iloc[0].__geo_interface__)
    annual_image = ee.Image(ASSET_ID)

    print(f"Iniciando {len(years) * len(layers)} exportações para a pasta do Drive: {args.drive_folder}")
    for year in years:
        image = annual_image.select(f"classification_{year}")
        for layer in layers:
            task_id = export_layer(image, region, year, layer, args.drive_folder)
            print(f"{year} | {layer} | tarefa Earth Engine: {task_id}")

    print("\nAs tarefas são assíncronas. Acompanhe o andamento no painel Tasks do Earth Engine.")
    print("Depois de concluídas, baixe os GeoJSONs do Google Drive para backend/data/raw/mapbiomas_exports/.")


if __name__ == "__main__":
    main()
