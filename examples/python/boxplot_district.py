"""Click a district box to highlight its Manhattan neighborhoods (Gallery P08)."""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

neighborhoods = ak.GeoJSON(
    "neighborhoods",
    url=(DATA_DIR / "mnt_neighs_proj.geojson").as_uri(),
    coordinate_format="EPSG:3395",
)
click = ak.point("districts")
boxes = ak.Boxplot(neighborhoods, "cdta2020", "shape_area", selection=click, hover=True,
                   title="Area by district", axis_labels=["District", "Area"], width="auto", height=380)
spec = ak.Spec(data=[neighborhoods], views=[ak.Map([ak.Layer(neighborhoods)], camera=ak.Camera(fit_bounds=True)), boxes],
               links=[ak.Link(click, neighborhoods.name)])

if __name__ == "__main__":
    spec.window(height="800px")
