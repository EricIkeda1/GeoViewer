from pathlib import Path
from functools import lru_cache
import json
import logging
import os

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

logger = logging.getLogger('geoviewer.timeline')
logger.setLevel(logging.INFO)

from .schemas import PredictionRequest, PredictionResponse

try:
    from data_sources.ibge_boundary import load_ibge_municipality
except ImportError:
    load_ibge_municipality = None

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
METADATA_PATH = ARTIFACTS / "model_metadata.json"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
HISTORICAL_DATA = PROJECT_ROOT / "frontend" / "public" / "data"

app = FastAPI(
    title="GeoViewer Urban Growth API",
    description="API experimental para estimar probabilidade de expansão urbana.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def load_metadata() -> dict:
    if not METADATA_PATH.exists():
        return {"trained": False, "message": "Nenhum modelo foi treinado ainda."}
    return json.loads(METADATA_PATH.read_text(encoding="utf-8"))


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "geoviewer-urban-growth-api"}


@app.get("/model/status")
def model_status() -> dict:
    metadata = load_metadata()
    return {
        "trained": metadata.get("trained", False),
        "models": metadata.get("models", {}),
        "message": metadata.get("message"),
    }


@app.post("/predict/{model_name}", response_model=PredictionResponse)
def predict(model_name: str, request: PredictionRequest) -> PredictionResponse:
    if model_name not in {"random_forest", "xgboost"}:
        raise HTTPException(status_code=404, detail="Modelo desconhecido.")

    model_path = ARTIFACTS / f"{model_name}.joblib"
    if not model_path.exists():
        raise HTTPException(
            status_code=409,
            detail="Modelo ainda não treinado. Consulte backend/ml/README.md.",
        )

    metadata = load_metadata()
    expected_features = metadata.get("feature_columns", [])
    if not expected_features:
        raise HTTPException(status_code=409, detail="Metadados de treinamento incompletos.")

    missing = [name for name in expected_features if name not in request.features]
    if missing:
        raise HTTPException(
            status_code=422,
            detail={"message": "Características obrigatórias ausentes.", "missing": missing},
        )

    try:
        model = joblib.load(model_path)
        row = pd.DataFrame(
            [{name: request.features[name] for name in expected_features}],
            columns=expected_features,
        )
        probability = float(model.predict_proba(row)[0][1])
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Não foi possível processar as características enviadas: {exc}",
        ) from exc

    if probability >= 0.7:
        interpretation = "probabilidade estimada alta"
    elif probability >= 0.4:
        interpretation = "probabilidade estimada intermediária"
    else:
        interpretation = "probabilidade estimada baixa"

    return PredictionResponse(
        model=model_name,
        probability=round(probability, 4),
        interpretation=interpretation,
        disclaimer=(
            "Estimativa experimental condicionada aos dados e ao período de treinamento. "
            "Não representa previsão oficial nem garantia de urbanização."
        ),
    )


@lru_cache(maxsize=1)
def _municipality_geometry():
    """Carrega a geometria oficial IBGE de Ibiporã em WGS84."""
    if load_ibge_municipality is None:
        raise RuntimeError("Módulo de limite municipal do IBGE indisponível.")
    municipality = load_ibge_municipality()
    return municipality


@app.get("/boundary")
def municipality_boundary() -> dict:
    """Entrega o limite oficial usado como referência espacial única."""
    try:
        municipality = _municipality_geometry()
        return json.loads(municipality.to_json())
    except Exception as exc:
        logger.exception("Não foi possível carregar o limite municipal do IBGE.")
        raise HTTPException(
            status_code=503,
            detail=f"Limite municipal do IBGE indisponível: {exc}",
        ) from exc


@lru_cache(maxsize=20)
def _landsat_tile_url(year: int) -> tuple[str, int]:
    """Cria um mosaico anual Landsat para visualização histórica de Ibiporã."""
    import ee

    project = os.getenv("EE_PROJECT_ID")
    if not project:
        raise RuntimeError("EE_PROJECT_ID não está configurado em backend/.env.")

    ee.Initialize(project=project)
    municipality = _municipality_geometry()
    region = ee.Geometry(municipality.geometry.iloc[0].__geo_interface__)

    def mask_clouds(image):
        qa = image.select("QA_PIXEL")
        mask = (
            qa.bitwiseAnd(1 << 1).eq(0)
            .And(qa.bitwiseAnd(1 << 3).eq(0))
            .And(qa.bitwiseAnd(1 << 4).eq(0))
        )
        return image.updateMask(mask)

    def prepare_landsat_57(image):
        image = mask_clouds(image)
        rgb = (
            image.select(["SR_B3", "SR_B2", "SR_B1"], ["red", "green", "blue"])
            .multiply(0.0000275)
            .add(-0.2)
        )
        return rgb.copyProperties(image, ["system:time_start"])

    def prepare_landsat_89(image):
        image = mask_clouds(image)
        rgb = (
            image.select(["SR_B4", "SR_B3", "SR_B2"], ["red", "green", "blue"])
            .multiply(0.0000275)
            .add(-0.2)
        )
        return rgb.copyProperties(image, ["system:time_start"])

    start = f"{year}-01-01"
    end = f"{year + 1}-01-01"
    collections = []

    if year <= 2012:
        collections.append(
            ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
            .filterDate(start, end)
            .filterBounds(region)
            .map(prepare_landsat_57)
        )
        collections.append(
            ee.ImageCollection("LANDSAT/LE07/C02/T1_L2")
            .filterDate(start, end)
            .filterBounds(center)
            .map(prepare_landsat_57)
        )
    else:
        collections.append(
            ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
            .filterDate(start, end)
            .filterBounds(center)
            .map(prepare_landsat_89)
        )
        if year >= 2021:
            collections.append(
                ee.ImageCollection("LANDSAT/LC09/C02/T1_L2")
                .filterDate(start, end)
                .filterBounds(center)
                .map(prepare_landsat_89)
            )

    collection = collections[0]
    for additional in collections[1:]:
        collection = collection.merge(additional)

    image_count = int(collection.size().getInfo())
    if image_count == 0:
        raise RuntimeError(f"Não há cenas Landsat disponíveis para {year} nessa região.")

    composite = collection.median().clip(region)
    map_info = composite.getMapId({
        "bands": ["red", "green", "blue"],
        "min": 0.02,
        "max": 0.30,
        "gamma": 1.25,
    })
    return map_info["tile_fetcher"].url_format, image_count


@app.get("/timeline/{year}/satellite")
def timeline_satellite(year: int) -> dict:
    if year < 1985 or year > 2025:
        raise HTTPException(
            status_code=422,
            detail="Imagens históricas Landsat disponíveis neste recurso entre 1985 e 2025.",
        )
    try:
        tile_url, image_count = _landsat_tile_url(year)
        logger.info("Imagem histórica Landsat pronta | ano=%s | cenas=%s", year, image_count)
        return {
            "year": year,
            "available": True,
            "tile_url": tile_url,
            "source": "USGS/NASA Landsat Collection 2 Level-2",
            "resolution_m": 30,
            "image_count": image_count,
        }
    except Exception as exc:
        logger.exception("Falha ao preparar imagem Landsat para %s", year)
        raise HTTPException(
            status_code=503,
            detail=f"Imagem histórica indisponível para {year}: {exc}",
        ) from exc


@app.get("/timeline/{year}")
def timeline_year(year: int) -> dict:
    if year < 1985 or year > 2030:
        raise HTTPException(status_code=422, detail="Ano fora do intervalo permitido (1985–2030).")

    is_forecast = year > 2025
    urban_path = (
        HISTORICAL_DATA / "urban" / "forecast" / f"urban_{year}.geojson"
        if is_forecast
        else HISTORICAL_DATA / "urban" / f"urban_{year}.geojson"
    )
    water_path = HISTORICAL_DATA / "water" / f"water_{year}.geojson"

    def read_layer(path: Path, layer_name: str):
        if not path.is_file():
            logger.warning("Ano %s | camada %s | arquivo ausente: %s", year, layer_name, path)
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.exception("Ano %s | camada %s | erro ao ler GeoJSON", year, layer_name)
            raise HTTPException(status_code=500, detail=f"Falha ao ler camada {layer_name}.") from exc
        if not isinstance(payload, dict) or payload.get("type") != "FeatureCollection" or not isinstance(payload.get("features"), list):
            logger.error("Ano %s | camada %s | GeoJSON inválido", year, layer_name)
            raise HTTPException(status_code=500, detail=f"GeoJSON inválido para a camada {layer_name}.")
        logger.info("Ano %s | camada %s | %s feições carregadas", year, layer_name, len(payload["features"]))
        return payload

    urban = read_layer(urban_path, "urbanização")
    water = read_layer(water_path, "água")
    counts = {
        "urban": len(urban["features"]) if urban else 0,
        "water": len(water["features"]) if water else 0,
    }
    logger.info("Linha do tempo atualizada | ano=%s | urbanização=%s | água=%s", year, counts["urban"], counts["water"])
    return {
        "year": year,
        "source": "experimental_forecast" if is_forecast else "mapbiomas_collection_11",
        "urban": urban,
        "water": water,
        "counts": counts,
        "available": {"urban": counts["urban"] > 0, "water": counts["water"] > 0},
    }
