"""Run the ESA OpenSR SEN2-SR model on a four-band Sentinel-2 GeoTIFF.

Input bands must be raw Sentinel-2 SR digital numbers in B04/B03/B02/B08 order.
The output keeps the source CRS and bounds while using a 4x finer pixel grid.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np


def _starts(length: int, tile_size: int, stride: int) -> list[int]:
    if length <= tile_size:
        return [0]
    values = list(range(0, length - tile_size + 1, stride))
    last = length - tile_size
    if values[-1] != last:
        values.append(last)
    return values


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    parser.add_argument("--tile-size", type=int, default=64)
    parser.add_argument("--overlap", type=int, default=8)
    args = parser.parse_args()

    if args.tile_size < 32 or args.overlap < 1 or args.overlap * 2 >= args.tile_size:
        raise SystemExit("Use tile-size >= 32 e overlap entre 1 e metade do tile.")

    try:
        import rasterio
        import torch
        from affine import Affine
        from rasterio.windows import Window
        from opensr_srgan import load_inference_model
    except ImportError as exc:
        raise SystemExit(
            "Dependências ausentes. Instale backend/requirements-super-resolution.txt."
        ) from exc

    if not args.input.is_file():
        raise SystemExit(f"Arquivo de entrada não encontrado: {args.input}")

    device = "cuda" if args.device == "auto" and torch.cuda.is_available() else args.device
    if device == "auto":
        device = "cpu"
    if device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("CUDA foi solicitado, mas não está disponível nesta instalação do PyTorch.")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    model = load_inference_model("SEN2-SR", map_location="cpu").to(device).eval()

    with rasterio.open(args.input) as source:
        if source.count < 4:
            raise SystemExit("O GeoTIFF precisa conter as quatro bandas B04/B03/B02/B08.")
        width, height = source.width, source.height
        tile_size = args.tile_size
        stride = tile_size - 2 * args.overlap
        xs = _starts(width, tile_size, stride)
        ys = _starts(height, tile_size, stride)

        profile = source.profile.copy()
        profile.update(
            driver="GTiff",
            width=width * 4,
            height=height * 4,
            count=4,
            dtype="float32",
            transform=source.transform * Affine.scale(0.25, 0.25),
            nodata=None,
            compress="deflate",
            predictor=3,
            tiled=True,
            blockxsize=256,
            blockysize=256,
        )

        with rasterio.open(args.output, "w", **profile) as destination:
            total = len(xs) * len(ys)
            done = 0
            for yi, y in enumerate(ys):
                for xi, x in enumerate(xs):
                    window = Window(x, y, tile_size, tile_size)
                    patch = source.read(
                        indexes=[1, 2, 3, 4],
                        window=window,
                        boundless=True,
                        fill_value=0,
                    ).astype(np.float32, copy=False)
                    tensor = torch.from_numpy(np.nan_to_num(patch, nan=0.0))[None]

                    with torch.inference_mode():
                        prediction = model.predict_step(tensor.to(device))
                    sr = prediction.squeeze(0).detach().cpu().numpy().astype(np.float32, copy=False)

                    left = 0 if xi == 0 else (xs[xi - 1] + tile_size + x) // 2 - x
                    right = min(tile_size, width - x) if xi == len(xs) - 1 else (x + tile_size + xs[xi + 1]) // 2 - x
                    top = 0 if yi == 0 else (ys[yi - 1] + tile_size + y) // 2 - y
                    bottom = min(tile_size, height - y) if yi == len(ys) - 1 else (y + tile_size + ys[yi + 1]) // 2 - y

                    crop = sr[:, top * 4:bottom * 4, left * 4:right * 4]
                    out_x, out_y = (x + left) * 4, (y + top) * 4
                    out_window = Window(out_x, out_y, crop.shape[2], crop.shape[1])
                    destination.write(crop, window=out_window)

                    done += 1
                    print(f"Blocos processados: {done}/{total}", end="\r", flush=True)

    print(f"\nImagem super-resolvida salva em: {args.output}")
    print("A grade de saída é 2,5 m; isso é uma reconstrução de IA, não uma nova captura de 2,5 m.")


if __name__ == "__main__":
    main()
