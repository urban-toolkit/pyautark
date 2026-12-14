#!/usr/bin/env python3
"""Update and drop — a table of monthly counts is changed in place: the rows of February and March take new counts
(`strategy="update"`, matched by `month`), and a scratch table is dropped (guide: autk-db/updating-tables). autk-db
puts the rows it updated after the others, so the bars read 1, 4, 2, 3."""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

months = ak.JSON("months", values=[{"month": m, "trips": t} for m, t in [(1, 120), (2, 0), (3, 0), (4, 180)]])
scratch = ak.JSON("scratch", values=[{"note": "loaded, then dropped"}])

spec = ak.Spec(
    metadata=ak.Metadata(title="Update and Drop"),
    data=[months, scratch],
    transforms=[
        ak.Update(months, "update", rows=[{"month": 2, "trips": 150}, {"month": 3, "trips": 165}], id_column="month"),
        ak.Drop(scratch),
    ],
    views=[
        ak.Barchart(months, x="month", y="trips", name="months", title="Trips by month", axis_labels=["Month", "Trips"], width=760),
    ],
)

if __name__ == "__main__":
    spec.window(height="520px")
