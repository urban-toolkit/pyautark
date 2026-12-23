"""Group, rank and annotate three views of the same rows."""
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak

sales = ak.JSON("sales", values=[
    {"day": "Mon", "city": "Boston", "store": "A", "visits": 1, "amount": 0},
    {"day": "Mon", "city": "Denver", "store": "B", "visits": 2, "amount": 10},
    {"day": "Tue", "city": "Boston", "store": "C", "visits": 4, "amount": 20},
    {"day": "Tue", "city": "Denver", "store": "D", "visits": 5, "amount": 40},
])
grouped = ak.Barchart(sales, "day", "amount", group_by="city", name="grouped",
                      scales={"x": ["Tue", "Mon"], "y": [0, 50]}, height=240)
ranked = ak.Barchart(sales, "store", "amount", selection=ak.point("ranked"),
                     filter={"attribute": "amount", "op": ">", "value": 0},
                     top_k={"k": 1, "others": "Rest"}, height=240)
trend = ak.Scatterplot(sales, "visits", "amount", name="trend", height=240,
                       scales={"x": [0, 6], "y": [0, 50]}, annotations=[
                           {"id": "fit", "type": "line", "fit": "linear", "label": "Fit"},
                           {"id": "center", "type": "point", "x": "mean", "y": "mean", "label": "Centroid"},
                       ])
spec = ak.Spec(data=[sales], views=[grouped, ranked, trend])

if __name__ == "__main__":
    spec.window(height="760px")
