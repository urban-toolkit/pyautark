#!/usr/bin/env python3
"""Terrain from a raster — Niteroi's summer land surface temperature raises the ground (a relief of heat, in degrees),
and the same band colors it, from a diverging scheme centered on 30 °C (guide: autk-map/terrain, fixed elevation)."""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

temperature = ak.GeoTIFF("temperature", url=(DATA_DIR / "niteroi_lst_verao_2001_2024.tif").as_uri())

spec = ak.Spec(
    metadata=ak.Metadata(title="Terrain from a Raster"),
    data=[temperature],
    views=[
        ak.Map(
            terrain=ak.Terrain(temperature, band="band_24"),
            camera=ak.Camera(pitch=50, bearing=20),
            layers=[
                ak.Layer(
                    temperature,
                    id="temperature",
                    legend=True,
                    transfer_function=ak.TransferFunction(opacity_min=1, opacity_max=1),
                ).encode(color=ak.field("band_24", ak.Scale(scheme="RdBu", center=30, reverse=True))),
            ],
        )
    ],
)

if __name__ == "__main__":
    spec.window(height="760px")
