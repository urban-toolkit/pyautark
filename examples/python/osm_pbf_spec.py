#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


BASE_DIR = Path(__file__).resolve().parents[1]

with (BASE_DIR / "specs" / "osm_pbf_spec.json").open(encoding="utf-8") as f:
    spec = json.load(f)

spec["data"][0]["pbfFileUrl"] = (BASE_DIR / "data" / "lower_mnt.osm.pbf").resolve().as_uri()


if __name__ == "__main__":
    ak.open_window(spec, height="760px")
