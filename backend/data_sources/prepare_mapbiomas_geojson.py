"""Prepara GeoJSONs baixados do Google Drive para o frontend do GeoViewer."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = ROOT / "data" / "raw" / "mapbiomas_exports"
DEFAULT_OUTPUT = ROOT / "frontend" / "public" / "data"


def main() -> None:
    parser = argparse.ArgumentParser(description="Organiza GeoJSONs anuais do MapBiomas.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    copied = 0
    for source in sorted(args.input.glob("*.geojson")):
        name = source.stem.lower()
        parts = name.replace("-", "_").split("_")
        layer = next((candidate for candidate in ("urban", "water") if candidate in parts), None)
        year = next((part for part in parts if len(part) == 4 and part.isdigit()), None)
        if layer is None or year is None:
            print(f"Ignorado (nome não reconhecido): {source.name}")
            continue

        try:
            payload = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            print(f"GeoJSON inválido: {source.name} ({error})")
            continue
        if payload.get("type") != "FeatureCollection" or not isinstance(payload.get("features"), list):
            print(f"GeoJSON não é FeatureCollection: {source.name}")
            continue

        destination_dir = args.output / ("urban" if layer == "urban" else "water")
        destination_dir.mkdir(parents=True, exist_ok=True)
        destination = destination_dir / f"{layer}_{year}.geojson"
        shutil.copy2(source, destination)
        copied += 1
        print(f"{source.name} -> {destination.relative_to(ROOT)} ({len(payload['features'])} feições)")

    print(f"\nArquivos preparados: {copied}")


if __name__ == "__main__":
    main()
