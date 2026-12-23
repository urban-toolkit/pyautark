# Example data

Every file in this folder is listed below with its source. The data files keep their sources' terms; the MIT license
of pyautark covers the code, not these files.

## Gallery fixtures

The following five inputs come from [Autark Gallery 5.0.0](https://github.com/urban-toolkit/autark/tree/27750076fdacf02151cc8eb27947717d54d32c59/gallery/public/data).
Keeping the small extracts locally lets the examples and browser tests run without downloading
live data or a month of taxi records. The full parity benchmark reads the upstream originals
independently. Source terms apply to these data files.

| File here | Gallery file | Source and processing |
| --- | --- | --- |
| `monaco.osm.pbf` | Same name | © OpenStreetMap contributors. Unmodified extract under the [Open Database License](https://www.openstreetmap.org/copyright). |
| `lisbon-population-2020.tif` | Same name | [WorldPop, Portugal 2020](https://hub.worldpop.org/Global1_2000-2020), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The Gallery cropped the raster to Lisbon. |
| `lisbon-corine-2018-rgb.tif` | Same name | Copernicus Land Monitoring Service / EEA, [CORINE Land Cover 2018](https://land.copernicus.eu/en/products/corine-land-cover/clc2018). Contains modified Copernicus Service information 2018. The Gallery cropped the data and encoded classes as RGB colors. [Data policy](https://land.copernicus.eu/en/data-policy). |
| `taxi_routes.csv` | `taxi-gallery-trips.csv` | [NYC Taxi and Limousine Commission](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), January 2024 yellow taxi trips. The Gallery selected 90,432 trips and retained zone IDs, hour, weekend flag, duration and fare. |
| `taxi_zones.geojson` | `taxi-gallery-zones.geojson` | NYC TLC taxi zone boundaries, processed by the Gallery. In Howard Beach (124), one exterior ring was inside another. Removing the nested polygon preserves the footprint and makes the geometry valid. |

The Gallery documents [raster credits](https://github.com/urban-toolkit/autark/blob/27750076fdacf02151cc8eb27947717d54d32c59/gallery/src/autk-map/geotiff-vis.html)
and [taxi preparation](https://github.com/urban-toolkit/autark/blob/27750076fdacf02151cc8eb27947717d54d32c59/gallery/scripts/prepare-taxi-gallery.py).

## Other files shared with Autark

These are the files Autark's own Gallery and use cases read, copied from
[`gallery/public/data`](https://github.com/urban-toolkit/autark/tree/main/gallery/public/data) and
[`usecases/public/data`](https://github.com/urban-toolkit/autark/tree/main/usecases/public/data) without changes.

| File here | What it holds | Source |
| --- | --- | --- |
| `lower_mnt.osm.pbf` | An OpenStreetMap extract of Lower Manhattan. | © OpenStreetMap contributors, [Open Database License](https://www.openstreetmap.org/copyright). |
| `mnt_roads.geojson` | 8,167 Manhattan road segments, in degrees. The columns (`u`, `v`, `key`, `osmid`, ...) are those of an OSMnx street network export. | © OpenStreetMap contributors, [Open Database License](https://www.openstreetmap.org/copyright). |
| `mnt_neighs.geojson` | The 38 Neighborhood Tabulation Areas of Manhattan, in degrees. | NYC Department of City Planning, 2020 Neighborhood Tabulation Areas, published as [NYC Open Data](https://opendata.cityofnewyork.us/). |
| `mnt_neighs_proj.geojson` | The same 38 areas in World Mercator meters (EPSG:3395). | As above. |
| `mnt_neighs_proj_landuse.geojson` | The projected areas with a `landuse` column (`Commercial`, `Mixed` or `Residential`). | As above. The `landuse` labels come from Autark's use cases; upstream does not document how they were assigned, so read them as illustrative. |
| `noise.csv` | 5,000 NYC 311 service requests created in January 2024, in all five boroughs and of every complaint type (noise is one of the largest). | [NYC Open Data](https://opendata.cityofnewyork.us/), 311 Service Requests. |
| `parking.csv` | 14,155 NYC 311 parking complaints created from January 1 to 10, 2025. | NYC Open Data, 311 Service Requests. |
| `noise_manhattan_clean.csv` | 2,538 noise complaints in Manhattan in March 2025, reduced to a key, latitude, longitude and date. | Derived from NYC 311 Service Requests for Autark's use cases. |
| `niteroi_lst_verao_2001_2024.tif` | A land surface temperature raster of Niterói, Brazil, for the summers of 2001 to 2024 (as its name says). | Autark's use cases. Upstream does not document the satellite product or the processing. |

The 311 files are public records and include the street address of each request, as published by the city.

## Files only in this repository

| File here | What it holds | Source |
| --- | --- | --- |
| `nyc_neigs.csv`, `nyc_neigs.json` | The 262 Neighborhood Tabulation Areas of New York City, with the geometry as WKT (`the_geom`). The two files hold the same rows. | NYC Department of City Planning, 2020 Neighborhood Tabulation Areas, exported from NYC Open Data. |
| `neighborhoods.geojson` | Two squares in Manhattan. | Written by hand for the examples. |
| `trees.csv` | Four points with a species. | Written by hand for the examples. |
| `mnt_pois_proj.geojson` | Nine points in World Mercator meters, used only as a small point layer. Their properties (`National Park`, `$ Obligated`, `State`) are unrelated to the map. | Not recorded: the file came with the first import of the examples. |

## Taxi data and reuse

The project reports that the taxi records were obtained through New York’s Freedom of
Information Law (FOIL). The files here come from the Gallery revision linked above.
NYC also publishes [2024 Yellow Taxi Trip Data](https://data.cityofnewyork.us/Transportation/2024-Yellow-Taxi-Trip-Data/rwwi-khbc)
and [NYC Taxi Zones](https://data.cityofnewyork.us/Transportation/NYC-Taxi-Zones/8meu-9t5y)
as open data. The [NYC Open Data FAQ](https://www.nyc.gov/opendata/get-started/FAQs)
permits unrestricted use. See the [city’s public data policies](https://cityofnewyork.github.io/opendatatsm/publicpolicies.html)
and [terms of use](https://www.nyc.gov/home/terms-of-use.page).

The Gallery selected 35 pickup and drop-off pairs, trips lasting 60–7,200 seconds and
positive fares up to $300. It stored the pickup hour, weekend flag and fare in cents.
It also combined and simplified 242 zones in Manhattan, Queens, Brooklyn and the Bronx
and converted their coordinates from EPSG:2263 to EPSG:4326. The table above describes
the additional Howard Beach correction in this repository.

## Verify the local copies

Run from the repository root with the Autark checkout described in the
[benchmark instructions](../../tests/parity/README.md). Four files must match byte for byte.
The fifth must match after removing exactly the nested polygon and serializing compact JSON.

```sh
python3 - <<'PY'
import json
import os
from pathlib import Path
import subprocess

revision = "27750076fdacf02151cc8eb27947717d54d32c59"
def upstream(name):
    return subprocess.check_output(["git", "-C", os.environ.get("AUTARK_REPO", "../autark"),
                                    "show", revision + ":gallery/public/data/" + name])

data = Path("examples/data")
for name in ["monaco.osm.pbf", "lisbon-population-2020.tif", "lisbon-corine-2018-rgb.tif", "taxi_routes.csv"]:
    original = "taxi-gallery-trips.csv" if name == "taxi_routes.csv" else name
    assert (data / name).read_bytes() == upstream(original), name

zones = json.loads(upstream("taxi-gallery-zones.geojson"))
beach = next(f for f in zones["features"] if f["properties"]["id"] == 124)
del beach["geometry"]["coordinates"][3]
assert (data / "taxi_zones.geojson").read_text() == json.dumps(zones, separators=(",", ":")) + "\n"
print("All five fixtures match")
PY
```
