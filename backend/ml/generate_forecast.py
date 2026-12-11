"""Generate a georeferenced urban-growth probability layer for a future year."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np

from geospatial_features import (
    PROJECT_ROOT,
    URBAN_DIR,
    WATER_DIR,
    build_grid,
    extract_features,
    grid_to_wgs84,
    _union_for_year,
)

ML_DIR = Path(__file__).resolve().parent
ARTIFACTS = ML_DIR.parent / "artifacts"
SCENARIOS = {
    "controlled": {"odds_multiplier": 0.65, "threshold": 0.50},
    "trend": {"odds_multiplier": 1.0, "threshold": 0.45},
    "accelerated": {"odds_multiplier": 1.5, "threshold": 0.40},
}


def adjust_odds(probabilities: np.ndarray, multiplier: float) -> np.ndarray:
    clipped = np.clip(probabilities, 1e-6, 1 - 1e-6)
    odds = clipped / (1 - clipped)
    adjusted = odds * multiplier
    return adjusted / (1 + adjusted)


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera cenário de expansão urbana com ML.")
    parser.add_argument("--base-year", type=int, default=2025)
    parser.add_argument("--year", type=int, default=2030)
    parser.add_argument("--scenario", choices=sorted(SCENARIOS), default="trend")
    parser.add_argument("--model", choices=["auto", "random_forest", "xgboost"], default="auto")
    parser.add_argument("--grid-size", type=int, default=250)
    parser.add_argument("--threshold", type=float, default=None)
    args = parser.parse_args()

    if args.year <= args.base_year or args.year - args.base_year > 5:
        raise SystemExit("A previsão atual suporta horizonte de 1 a 5 anos a partir do ano-base.")
    metadata_path = ARTIFACTS / "model_metadata.json"
    if not metadata_path.is_file():
        raise SystemExit("Modelos não treinados. Execute primeiro backend/ml/train.py.")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    available_models = metadata.get("models", {})
    model_name = args.model
    if model_name == "auto":
        if not available_models:
            raise SystemExit("Metadados não contêm modelos avaliados.")
        model_name = max(
            available_models,
            key=lambda name: available_models[name].get("average_precision", 0),
        )
    model_path = ARTIFACTS / f"{model_name}.joblib"
    if not model_path.is_file():
        raise SystemExit(f"Artefato ausente: {model_path}")
    feature_columns = metadata.get("feature_columns", [])
    if not feature_columns:
        raise SystemExit("Metadados não contêm as variáveis do treinamento.")

    grid = build_grid(args.grid_size)
    urban = _union_for_year(URBAN_DIR, "urban", args.base_year)
    water = _union_for_year(WATER_DIR, "water", args.base_year)
    if urban is None:
        raise SystemExit(f"Camada urban_{args.base_year}.geojson não encontrada.")
    features = extract_features(grid, args.base_year, urban, water)
    X = features.reindex(columns=feature_columns)
    model = joblib.load(model_path)
    raw_probabilities = model.predict_proba(X)[:, 1]
    scenario = SCENARIOS[args.scenario]
    probabilities = adjust_odds(raw_probabilities, scenario["odds_multiplier"])
    threshold = args.threshold if args.threshold is not None else scenario["threshold"]

    current_fractions = features["urban_fraction"].to_numpy()
    selected = (current_fractions < 0.05) & (probabilities >= threshold)
    if not selected.any():
        raise SystemExit(
            "O modelo não selecionou células para este cenário. Revise a validação, "
            "o limiar ou a disponibilidade de dados históricos."
        )

    output_grid = grid_to_wgs84(grid.loc[selected].copy())
    output_grid["probability"] = probabilities[selected].round(4)
    output_grid["scenario"] = args.scenario
    output_grid["base_year"] = args.base_year
    output_grid["forecast_year"] = args.year
    output_grid["model"] = model_name
    output_grid["kind"] = "ml_forecast"
    output_dir = PROJECT_ROOT / "frontend" / "public" / "data" / "urban" / "forecast"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"urban_{args.year}_{args.scenario}.geojson"
    output_grid.to_file(output_path, driver="GeoJSON")

    # Keep the original API's default forecast filename working for the trend scenario.
    if args.scenario == "trend":
        output_grid.to_file(output_dir / f"urban_{args.year}.geojson", driver="GeoJSON")

    print(f"Previsão salva: {output_path}")
    print(f"Modelo: {model_name} | cenário: {args.scenario} | limiar: {threshold:.2f}")
    print(f"Células selecionadas: {int(selected.sum())} de {len(grid)}")
    print(f"Probabilidade média das células selecionadas: {float(probabilities[selected].mean()):.3f}")
    print("ATENÇÃO: projeção experimental, não representa autorização ou garantia de urbanização.")


if __name__ == "__main__":
    main()
