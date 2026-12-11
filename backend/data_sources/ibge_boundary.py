"""Download e prepara o limite municipal oficial de Ibiporã (IBGE 2025).

O ZIP estadual é baixado do FTP público do IBGE. O arquivo bruto fica em
data/raw/ibge (ignorado pelo Git); o limite filtrado é exportado em GeoJSON
para uso pelo backend e pelo frontend.
"""
from __future__ import annotations

import zipfile
from pathlib import Path
from urllib.request import Request, urlopen

import geopandas as gpd

ROOT = Path(__file__).resolve().parents[2]
IBGE_CODE = "4109807"  # Ibiporã - Paraná
IBGE_ZIP_URL = (
    "https://geoftp.ibge.gov.br/organizacao_do_territorio/"
    "malhas_territoriais/malhas_municipais/municipio_2025/UFs/PR/"
    "PR_Municipios_2025.zip"
)
RAW_DIR = ROOT / "data" / "raw" / "ibge" / "municipios_pr"
ZIP_PATH = RAW_DIR / "PR_Municipios_2025.zip"
RAW_GEOJSON = ROOT / "data" / "raw" / "ibge" / "ibipora_4109807.geojson"
FRONTEND_GEOJSON = ROOT / "frontend" / "public" / "data" / "ibipora.geojson"


def _download_zip(force: bool = False) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if force or not ZIP_PATH.exists():
        print("Baixando a malha municipal 2025 do IBGE (Paraná)...")
        request = Request(IBGE_ZIP_URL, headers={"User-Agent": "GeoViewer/1.0"})
        with urlopen(request, timeout=120) as response, ZIP_PATH.open("wb") as output:
            while chunk := response.read(1024 * 1024):
                output.write(chunk)
        print(f"Arquivo baixado: {ZIP_PATH}")
    return ZIP_PATH


def _extract_zip(zip_path: Path) -> list[Path]:
    # Evita extração de caminhos arbitrários contidos no ZIP.
    with zipfile.ZipFile(zip_path) as archive:
        destination = RAW_DIR.resolve()
        for member in archive.infolist():
            target = (RAW_DIR / member.filename).resolve()
            if target != destination and destination not in target.parents:
                raise RuntimeError(f"Caminho inválido no ZIP do IBGE: {member.filename}")
        archive.extractall(RAW_DIR)
    shapefiles = list(RAW_DIR.rglob("*.shp"))
    if not shapefiles:
        raise FileNotFoundError("O ZIP do IBGE foi extraído, mas nenhum .shp foi encontrado.")
    return shapefiles


def load_ibge_municipality(force_download: bool = False) -> gpd.GeoDataFrame:
    """Retorna Ibiporã em EPSG:4326, obtido da malha oficial IBGE 2025."""
    zip_path = _download_zip(force=force_download)
    shapefiles = _extract_zip(zip_path)

    municipalities = None
    for shapefile in shapefiles:
        candidate = gpd.read_file(shapefile)
        code_column = next(
            (column for column in ("CD_MUN", "CD_GEOCMU", "CD_GEOCODM") if column in candidate.columns),
            None,
        )
        if code_column is None:
            continue
        codes = candidate[code_column].astype(str).str.replace(r"\\.0$", "", regex=True).str.zfill(7)
        selected = candidate.loc[codes == IBGE_CODE].copy()
        if not selected.empty:
            municipalities = selected
            break

    if municipalities is None or municipalities.empty:
        raise RuntimeError(
            "Ibiporã (código IBGE 4109807) não foi encontrado na malha. "
            "Confira a versão do arquivo e os campos do Shapefile."
        )

    municipalities = municipalities.to_crs("EPSG:4326")
    municipalities = municipalities[["geometry"]].copy()
    municipalities["CD_MUN"] = IBGE_CODE
    municipalities["NM_MUN"] = "Ibiporã"
    municipalities["SIGLA_UF"] = "PR"
    municipalities = municipalities[["CD_MUN", "NM_MUN", "SIGLA_UF", "geometry"]]
    municipalities["geometry"] = municipalities.geometry.make_valid()
    return municipalities


def export_ibge_boundary(force_download: bool = False) -> tuple[Path, Path]:
    municipality = load_ibge_municipality(force_download=force_download)
    for output in (RAW_GEOJSON, FRONTEND_GEOJSON):
        output.parent.mkdir(parents=True, exist_ok=True)
        municipality.to_file(output, driver="GeoJSON", encoding="utf-8")
        print(f"GeoJSON salvo: {output}")
    return RAW_GEOJSON, FRONTEND_GEOJSON


if __name__ == "__main__":
    export_ibge_boundary()
    print("Limite municipal de Ibiporã preparado com sucesso.")
