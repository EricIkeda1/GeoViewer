from pathlib import Path
import json

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException

from .schemas import PredictionRequest, PredictionResponse

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
METADATA_PATH = ARTIFACTS / "model_metadata.json"

app = FastAPI(
    title="GeoViewer Urban Growth API",
    description="API experimental para estimar probabilidade de expansão urbana.",
    version="0.1.0",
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
