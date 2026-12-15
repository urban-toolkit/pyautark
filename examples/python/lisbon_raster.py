"""Lisbon population and CORINE 2018 land cover (Gallery B03).

Data from WorldPop 2020 and the Copernicus Land Monitoring Service, via Autark Gallery 5.0.0.
"""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak

DATA = Path(__file__).resolve().parents[1] / "data"
CORINE = {
    "Continuous urban fabric": "#e6004d",
    "Discontinuous urban fabric": "#ff0000",
    "Industrial or commercial units": "#cc4df2",
    "Road and rail networks": "#cc0000",
    "Port areas": "#e6cccc",
    "Airports": "#e6cce6",
    "Construction sites": "#ff4dff",
    "Green urban areas": "#ffa6ff",
    "Sport and leisure facilities": "#ffe6ff",
    "Non-irrigated arable land": "#ffffa8",
    "Permanently irrigated land": "#ffff00",
    "Olive groves": "#e6a600",
    "Pastures": "#e6e64d",
    "Complex cultivation patterns": "#ffe64d",
    "Agriculture with natural vegetation": "#e6cc4d",
    "Broad-leaved forest": "#80ff00",
    "Coniferous forest": "#00a600",
    "Mixed forest": "#4dff00",
    "Natural grasslands": "#ccf24d",
    "Moors and heathland": "#a6ff80",
    "Transitional woodland and shrub": "#a6f200",
    "Inland marshes": "#a6a6ff",
    "Salt marshes": "#ccccff",
    "Estuaries": "#a6ffe6",
}


def lisbon_spec(mode: str = "rgb", *, gallery: bool = False) -> ak.Spec:
    """Use published class colors, a direct RGB image or the population grid."""
    if mode not in ("rgb", "image", "population"):
        raise ValueError("Choose rgb, image or population")
    rgb = mode != "population"
    name = "land_cover" if rgb else "population"
    filename = "lisbon-corine-2018-rgb.tif" if rgb else "lisbon-population-2020.tif"
    url = "/data/" + filename if gallery else (DATA / filename).as_uri()
    raster = ak.GeoTIFF(name, url, coordinate_format="EPSG:4326", resample_method="nearest" if rgb else None)
    if rgb:
        layer = ak.Layer(raster, rgb_bands=("band_1", "band_2", "band_3"),
                         rgb_palette=CORINE if mode == "rgb" else None)
    else:
        layer = ak.Layer(raster).encode(color=ak.field("band_1", ak.Scale(scheme="YlOrRd", percentiles=(0, 98))))
    data, layers = [raster], [layer.style(opacity=0.78)]
    if gallery:
        # The benchmark serves the original Gallery extract and uses its workspace extent.
        area = ak.OSM("table_osm", layers=["surface", "water", "roads"], pbf_file_url="/data/lisbon.osm.pbf",
                      bbox=(-9.240416615, 38.669583380, -9.039583283, 38.820416713))
        data.insert(0, area)
        layers.extend(ak.Layer(area.layer_source(key)) for key in area.layers)
    slider = ak.MapParam("Raster opacity", "opacity", 0.78, layer=name)
    return ak.Spec(data=data, views=[ak.Map(layers, style="light", params=[slider])])


spec = lisbon_spec()

if __name__ == "__main__":
    spec.window(height="760px")
