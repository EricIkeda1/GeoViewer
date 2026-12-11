from pathlib import Path
import json
import logging

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

logger = logging.getLogger('geoviewer.timeline')
logger.setLevel(logging.INFO)

from .schemas import PredictionRequest, PredictionResponse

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
