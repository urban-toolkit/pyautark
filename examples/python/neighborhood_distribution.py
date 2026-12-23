"""Brush an area histogram or click an area/perimeter cell (Gallery P03 and P04)."""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


def distribution_spec(matrix: bool = False) -> ak.Spec:
    path = Path(__file__).resolve().parents[1] / "data" / "mnt_neighs_proj.geojson"
    areas = ak.GeoJSON("neighborhoods", url=path.as_uri(), coordinate_format="EPSG:3395")
    if matrix:
        selection = ak.point("cell")
        plot = ak.Heatmatrix(areas, x="shape_area", y="shape_leng", title="Neighborhood area and perimeter",
                             axis_labels=["Area", "Perimeter"], selection=selection, hover=True, width=760)
    else:
        selection = ak.interval("brush")
        plot = ak.Histogram(areas, x="shape_area", bins=10, title="Distribution",
                            selection=selection, hover=True, width=760)
    return ak.Spec(data=[areas], views=[ak.Map([ak.Layer(areas)]), plot],
                   links=[ak.Link(selection, target="neighborhoods")])


spec = distribution_spec()

if __name__ == "__main__":
    spec.window(height="760px")
