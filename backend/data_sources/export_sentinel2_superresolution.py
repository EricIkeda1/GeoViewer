"""Export an annual Sentinel-2 RGB+NIR GeoTIFF for OpenSR super-resolution.

Run from backend/: python data_sources/export_sentinel2_superresolution.py --year 2021
The task is created in Google Drive and must be downloaded to
backend/data/raw/super_resolution/sentinel2_<year>_rgbnir.tif.
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import ee
from dotenv import load_dotenv

from data_sources.ibge_boundary import load_ibge_municipality


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, required=True)
    args = parser.parse_args()

    if not 2017 <= args.year <= 2025:
        raise SystemExit("O modelo SEN2-SR requer Sentinel-2 SR: escolha um ano entre 2017 e 2025.")

    load_dotenv()
    project = os.getenv("EE_PROJECT_ID")
    if not project:
        raise SystemExit("Configure EE_PROJECT_ID no arquivo backend/.env.")

    ee.Initialize(project=project)
    municipality = load_ibge_municipality()
    region = ee.Geometry(municipality.geometry.iloc[0].__geo_interface__)

    def prepare(image):
        scl = image.select("SCL")
        clear = (
            scl.neq(0).And(scl.neq(1)).And(scl.neq(3))
            .And(scl.neq(7)).And(scl.neq(8)).And(scl.neq(9))
            .And(scl.neq(10)).And(scl.neq(11))
        )
        return image.updateMask(clear).select(["B4", "B3", "B2", "B8"])

    collection = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterDate(f"{args.year}-01-01", f"{args.year + 1}-01-01")
        .filterBounds(region)
        .filter(ee.Filter.lte("CLOUDY_PIXEL_PERCENTAGE", 80))
        .map(prepare)
    )
    count = int(collection.size().getInfo())
    if count == 0:
        raise SystemExit(f"Nenhuma cena Sentinel-2 SR encontrada para {args.year}.")

    image = collection.median().clip(region).toInt16()
    prefix = f"sentinel2_{args.year}_rgbnir"
    task = ee.batch.Export.image.toDrive(
        image=image,
        description=f"GeoViewer_{prefix}",
        folder="GeoViewer_SuperResolution",
        fileNamePrefix=prefix,
        region=region,
        scale=10,
        crs="EPSG:32722",
        maxPixels=1e13,
        fileFormat="GeoTIFF",
        formatOptions={"cloudOptimized": True},
    )
    task.start()
    print(f"Exportação iniciada: {prefix}.tif | cenas usadas: {count}")
    print(f"Task ID: {task.id}")
    print("Após concluir, baixe o GeoTIFF para data/raw/super_resolution/.")


if __name__ == "__main__":
    main()
