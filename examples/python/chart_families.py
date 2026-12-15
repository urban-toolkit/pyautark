"""Four views of illustrative park counts, sizes and visits."""
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak

parks = ak.JSON("parks", values=[
    {"district": district, "area": area, "visits": visits, "trees": trees}
    for district, area, visits, trees in [
        ("East", 2, 100, 12), ("East", 5, 230, 43), ("East", 7, 160, 28),
        ("West", 4, 140, 17), ("West", 6, 300, 50), ("North", 9, 360, 80),
    ]
])
spec = ak.Spec(data=[parks], layout=ak.Layout(type="grid", columns=2), views=[
    ak.Bubble(parks, "area", "visits", "trees", selection=ak.point("sizes"), width="auto", height=320,
              title="Visits by park area · bubble size shows tree count"),
    ak.Density(parks, "area", bandwidth=2, points=48, selection=ak.interval("areas"),
               title="Distribution of park area", width="auto", height=320),
    ak.Pie(parks, "district", selection=ak.point("counts"), title="Parks by district", width="auto", height=320),
    ak.Donut(parks, "district", "visits", selection=ak.point("visits"), title="Visits by district", width="auto", height=320),
])

if __name__ == "__main__":
    spec.window(height="760px")
