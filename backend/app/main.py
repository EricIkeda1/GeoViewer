from pathlib import Path
from functools import lru_cache
import json
import logging
import os

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Response, Query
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
SUPER_RESOLUTION_DATA = ROOT / "data" / "processed" / "super_resolution"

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


@lru_cache(maxsize=30)
def _satellite_tile_url(year: int) -> tuple[str, int, str, int]:
    """Cria mosaico anual com Sentinel-2 (10 m) ou Landsat (30 m), recortado a Ibiporã."""
    import ee

    project = os.getenv("EE_PROJECT_ID")
    if not project:
        raise RuntimeError("EE_PROJECT_ID não está configurado em backend/.env.")

    ee.Initialize(project=project)
    municipality = _municipality_geometry()
    region = ee.Geometry(municipality.geometry.iloc[0].__geo_interface__)

    if year >= 2017:
        def prepare_sentinel_sr(image):
            scl = image.select("SCL")
            clear = (
                scl.neq(0)
                .And(scl.neq(1))
                .And(scl.neq(3))
                .And(scl.neq(7))
                .And(scl.neq(8))
                .And(scl.neq(9))
                .And(scl.neq(10))
                .And(scl.neq(11))
            )
            return (
                image.updateMask(clear)
                .select(["B4", "B3", "B2"], ["red", "green", "blue"])
                .multiply(0.0001)
                .copyProperties(image, ["system:time_start"])
            )

        collection = (
            ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
            .filterDate(f"{year}-01-01", f"{year + 1}-01-01")
            .filterBounds(region)
            .filter(ee.Filter.lte("CLOUDY_PIXEL_PERCENTAGE", 80))
            .map(prepare_sentinel_sr)
        )
        source = "Copernicus Sentinel-2 SR Harmonized"
        resolution = 10
        vis = {"bands": ["red", "green", "blue"], "min": 0.02, "max": 0.30, "gamma": 1.12}
    elif year >= 2015:
        # O produto de reflectância de superfície Sentinel-2 SR começa em 2017.
        # Para 2015–2016 usamos o produto TOA, que já possui cobertura histórica.
        def prepare_sentinel_toa(image):
            qa = image.select("QA60")
            cloud_bit = 1 << 10
            cirrus_bit = 1 << 11
            clear = (
                qa.bitwiseAnd(cloud_bit).eq(0)
                .And(qa.bitwiseAnd(cirrus_bit).eq(0))
            )
            return (
                image.updateMask(clear)
                .select(["B4", "B3", "B2"], ["red", "green", "blue"])
                .multiply(0.0001)
                .copyProperties(image, ["system:time_start"])
            )

        collection = (
            ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
            .filterDate(f"{year}-01-01", f"{year + 1}-01-01")
            .filterBounds(region)
            .filter(ee.Filter.lte("CLOUDY_PIXEL_PERCENTAGE", 80))
            .map(prepare_sentinel_toa)
        )
        source = "Copernicus Sentinel-2 TOA Harmonized"
        resolution = 10
        vis = {"bands": ["red", "green", "blue"], "min": 0.02, "max": 0.30, "gamma": 1.12}
    else:
        def mask_clouds(image):
            qa = image.select("QA_PIXEL")
            mask = (
                qa.bitwiseAnd(1 << 1).eq(0)
                .And(qa.bitwiseAnd(1 << 2).eq(0))
                .And(qa.bitwiseAnd(1 << 3).eq(0))
                .And(qa.bitwiseAnd(1 << 4).eq(0))
                .And(qa.bitwiseAnd(1 << 5).eq(0))
            )
            return image.updateMask(mask)

        def prepare_landsat_57(image):
            image = mask_clouds(image)
            return (
                image.select(["SR_B3", "SR_B2", "SR_B1"], ["red", "green", "blue"])
                .multiply(0.0000275)
                .add(-0.2)
                .copyProperties(image, ["system:time_start"])
            )

        def prepare_landsat_89(image):
            image = mask_clouds(image)
            return (
                image.select(["SR_B4", "SR_B3", "SR_B2"], ["red", "green", "blue"])
                .multiply(0.0000275)
                .add(-0.2)
                .copyProperties(image, ["system:time_start"])
            )

        start_date, end_date = f"{year}-01-01", f"{year + 1}-01-01"
        collections = [
            ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
            .filterDate(start_date, end_date).filterBounds(region).map(prepare_landsat_57),
            ee.ImageCollection("LANDSAT/LE07/C02/T1_L2")
            .filterDate(start_date, end_date).filterBounds(region).map(prepare_landsat_57),
        ]
        if year >= 2013:
            collections.append(
                ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
                .filterDate(start_date, end_date).filterBounds(region).map(prepare_landsat_89)
            )
        collection = collections[0].merge(collections[1])
        if len(collections) > 2:
            collection = collection.merge(collections[2])
        source = "USGS/NASA Landsat Collection 2 Level-2"
        resolution = 30
        vis = {"bands": ["red", "green", "blue"], "min": 0.02, "max": 0.30, "gamma": 1.15}

    image_count = int(collection.size().getInfo())
    if image_count == 0:
        raise RuntimeError(f"Não há cenas de satélite disponíveis para {year} nessa região.")

    composite = collection.median().clip(region)
    map_info = composite.getMapId(vis)
    return map_info["tile_fetcher"].url_format, image_count, source, resolution


@app.get("/timeline/{year}/super-resolution/status")
def super_resolution_status(year: int) -> dict:
    """Informa se existe um GeoTIFF super-resolvido e pronto para servir em tiles."""
    if year < 2017 or year > 2025:
        return {
            "year": year,
            "available": False,
            "reason": "O preset SEN2-SR é destinado a imagens Sentinel-2 SR de 2017 a 2025.",
        }

    raster_path = SUPER_RESOLUTION_DATA / f"sentinel2_{year}_sr.tif"
    return {
        "year": year,
        "available": raster_path.is_file(),
        "source": "Copernicus Sentinel-2 SR Harmonized + ESA OpenSR SEN2-SR",
        "original_resolution_m": 10,
        "output_grid_m": 2.5,
        "scale_factor": 4,
        "kind": "ai_reconstruction",
        "disclaimer": (
            "Grade reconstruída por IA. Não representa uma nova captura física "
            "de 2,5 m nem comprova objetos individuais."
        ),
    }


@app.get("/timeline/{year}/super-resolution/{z}/{x}/{y}.png")
def super_resolution_tile(year: int, z: int, x: int, y: int) -> Response:
    """Serve tiles XYZ do GeoTIFF super-resolvido, mantendo sua georreferência."""
    status = super_resolution_status(year)
    if not status["available"]:
        raise HTTPException(status_code=404, detail="Imagem super-resolvida ainda não foi processada.")

    raster_path = SUPER_RESOLUTION_DATA / f"sentinel2_{year}_sr.tif"
    try:
        from rio_tiler.io import Reader

        with Reader(str(raster_path)) as raster:
            tile = raster.tile(x, y, z, bands=(1, 2, 3))
            tile = tile.rescale(in_range=((200, 3000),), out_dtype="uint8")
            content = tile.render(img_format="PNG")
        return Response(content=content, media_type="image/png")
    except ImportError as exc:
        raise HTTPException(
            status_code=503,
            detail="Instale backend/requirements-super-resolution.txt para habilitar tiles de IA.",
        ) from exc
    except Exception as exc:
        logger.exception("Falha ao gerar tile super-resolvido | ano=%s | z=%s | x=%s | y=%s", year, z, x, y)
        raise HTTPException(status_code=503, detail=f"Falha ao gerar tile super-resolvido: {exc}") from exc


@app.get("/timeline/{year}/satellite")
def timeline_satellite(year: int) -> dict:
    if year < 1985 or year > 2025:
        raise HTTPException(
            status_code=422,
            detail="Imagens históricas disponíveis neste recurso entre 1985 e 2025.",
        )
    try:
        tile_url, image_count, source, resolution = _satellite_tile_url(year)
        logger.info("Imagem histórica pronta | ano=%s | fonte=%s | cenas=%s", year, source, image_count)
        return {
            "year": year,
            "available": True,
            "tile_url": tile_url,
            "source": source,
            "resolution_m": resolution,
            "image_count": image_count,
        }
    except Exception as exc:
        logger.exception("Falha ao preparar imagem de satélite para %s", year)
        raise HTTPException(
            status_code=503,
            detail=f"Imagem histórica indisponível para {year}: {exc}",
        ) from exc


@app.get("/timeline/{year}")
def timeline_year(year: int, scenario: str = Query(default="trend", pattern="^(controlled|trend|accelerated)$")) -> dict:
    if year < 1985 or year > 2030:
        raise HTTPException(status_code=422, detail="Ano fora do intervalo permitido (1985–2030).")

    is_forecast = year > 2025
    urban_path = (
        HISTORICAL_DATA / "urban" / "forecast" / (f"urban_{year}_{scenario}.geojson" if scenario != "trend" else f"urban_{year}.geojson")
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
        "scenario": scenario if is_forecast else None,
        "forecast_disclaimer": "Projeção experimental de ML; não representa ocupação real nem decisão oficial de planejamento." if is_forecast else None,
        "urban": urban,
        "water": water,
        "counts": counts,
        "available": {"urban": counts["urban"] > 0, "water": counts["water"] > 0},
    }
