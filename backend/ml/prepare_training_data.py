"""Build cell-level training samples from historical MapBiomas GeoJSON layers.

A positive sample is a cell that was mostly non-urban at the start and crossed
the urbanization threshold five years later. No future variables enter X.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from geospatial_features import (
    URBAN_DIR,
    WATER_DIR,
    build_grid,
    extract_features,
    _union_for_year,
)

DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "data" / "processed" / "urban_growth_training.csv"


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepara dataset histórico de expansão urbana.")
    parser.add_argument("--years", default="all", help="Anos iniciais separados por vírgula ou 'all'.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--grid-size", type=int, default=250)
    parser.add_argument("--urban-threshold", type=float, default=0.05)
    args = parser.parse_args()

    available = sorted(
        int(path.stem.split("_")[-1])
        for path in URBAN_DIR.glob("urban_*.geojson")
        if path.stem.split("_")[-1].isdigit()
    )
    if args.years == "all":
        starts = [year for year in available if year + 5 in available]
    else:
        starts = [int(value.strip()) for value in args.years.split(",") if value.strip()]
    starts = [year for year in starts if year + 5 in available]
    if not starts:
        raise SystemExit(
            "Nenhum par de anos separado por cinco anos foi encontrado. "
            "Exporte as camadas urbanas anuais do MapBiomas antes do treinamento."
        )

    grid = build_grid(args.grid_size)
    samples = []
    for year in starts:
        print(f"Preparando janela {year} → {year + 5}...")
        start_urban = _union_for_year(URBAN_DIR, "urban", year)
        end_urban = _union_for_year(URBAN_DIR, "urban", year + 5)
        start_water = _union_for_year(WATER_DIR, "water", year)
        if start_urban is None or end_urban is None:
            continue

        features = extract_features(grid, year, start_urban, start_water)
        labels = []
        for cell in grid.geometry:
            area = max(float(cell.area), 1.0)
            start_fraction = float(cell.intersection(start_urban).area) / area
            end_fraction = float(cell.intersection(end_urban).area) / area
            # Exclude already urban cells; label only observed non-urban -> urban transitions.
            labels.append(
                1 if start_fraction < args.urban_threshold
                and end_fraction >= args.urban_threshold
                else 0
            )
        features["urbanized_within_5y"] = labels
        features = features[features["urban_fraction"] < args.urban_threshold].copy()
        samples.append(features)

    if not samples:
        raise SystemExit("Não foi possível construir amostras com os arquivos fornecidos.")
    dataset = pd.concat(samples, ignore_index=True)
    if dataset["urbanized_within_5y"].nunique() < 2:
        raise SystemExit(
            "O dataset contém apenas uma classe. São necessários anos históricos suficientes "
            "e transições urbanas observadas para treinar o classificador."
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    dataset.to_csv(args.output, index=False)
    positives = int(dataset["urbanized_within_5y"].sum())
    print(f"Dataset salvo: {args.output}")
    print(f"Amostras: {len(dataset)} | transições urbanas: {positives} | negativas: {len(dataset) - positives}")
    print(f"Janelas utilizadas: {starts}")


if __name__ == "__main__":
    main()
