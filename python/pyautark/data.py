from __future__ import annotations

import base64
import io
import math
import re
from dataclasses import dataclass
from typing import Any, Literal, Mapping, Sequence

from ._serialise import Serializable, exactly_one

OsmLayer = Literal["buildings", "roads", "parks", "water", "surface"]

LayerType = Literal[
    "surface",
    "parks",
    "water",
    "roads",
    "buildings",
    "points",
    "polygons",
    "polylines",
    "raster",
]

_GEOMETRY_LAYER_TYPES: dict[str, LayerType] = {
    "Polygon": "polygons",
    "MultiPolygon": "polygons",
    "LineString": "polylines",
    "MultiLineString": "polylines",
    "Point": "points",
    "MultiPoint": "points",
}


def _jsonable(value: Any) -> Any:
    """Convert pandas/numpy-laden structures into plain JSON-safe values.

    numpy scalars are unwrapped, non-finite floats become null (JSON.parse in
    browsers rejects NaN/Infinity), tuples become lists, and unknown objects
    fall back to their string representation.
    """
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    item_getter = getattr(value, "item", None)
    if callable(item_getter):
        # numpy scalar (e.g. int64/float64/bool_)
        return _jsonable(item_getter())
    return str(value)


def _infer_layer_type(features: Sequence[Mapping[str, Any]]) -> LayerType:
    geometry_types = {
        str((feature.get("geometry") or {}).get("type")) for feature in features
    }
    layer_types = {_GEOMETRY_LAYER_TYPES.get(g) for g in geometry_types}
    layer_types.discard(None)
    if len(layer_types) != 1:
        raise ValueError(
            f"Cannot infer layer_type from geometry types {sorted(geometry_types)}; "
            "pass layer_type explicitly"
        )
    (layer_type,) = layer_types
    assert layer_type is not None
    return layer_type


@dataclass(frozen=True)
class LatLngGeometry(Serializable):
    """Point geometry from two columns, written as UrbanSpec's ``geometryColumns``."""

    latitude: str
    longitude: str
    coordinate_format: str | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"latColumnName": self.latitude, "longColumnName": self.longitude}
        if self.coordinate_format is not None:
            out["coordinateFormat"] = self.coordinate_format
        return out


@dataclass(frozen=True)
class WktGeometry(Serializable):
    """Geometry from one WKT column, written as UrbanSpec's ``geometryColumns``."""

    column: str
    coordinate_format: str | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"wktColumnName": self.column}
        if self.coordinate_format is not None:
            out["coordinateFormat"] = self.coordinate_format
        return out


def latlng(latitude: str, longitude: str, coordinate_format: str | None = None) -> LatLngGeometry:
    return LatLngGeometry(latitude=latitude, longitude=longitude, coordinate_format=coordinate_format)


def wkt(column: str, coordinate_format: str | None = None) -> WktGeometry:
    return WktGeometry(column=column, coordinate_format=coordinate_format)


@dataclass(frozen=True)
class Workspace(Serializable):
    """How a workspace stores its tables: the CRS it holds them in and the grid their coordinates are rounded to.

    ``coordinate_format`` is an EPSG string such as ``"EPSG:4326"``; ``precision_grid`` is in that CRS's units (autk-db's
    default is ``EPSG:3395``, World Mercator in meters, on a ``0.01`` grid). Without ``name`` it sets the default
    workspace; with one, the workspace that sources, passes, maps and plots name as their ``workspace``.
    """

    coordinate_format: str
    precision_grid: float
    name: str | None = None

    def __post_init__(self) -> None:
        if not self.coordinate_format:
            raise ValueError("Workspace coordinate_format must not be empty")
        if not self.precision_grid > 0:
            raise ValueError(f"Workspace precision_grid must be greater than 0, got {self.precision_grid!r}")

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"coordinateFormat": self.coordinate_format, "precisionGrid": self.precision_grid}
        if self.name is not None:
            out["name"] = self.name
        return out


_TAG_SET_NAME = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_TAG_KEY = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_:.-]{0,254}$")


@dataclass(frozen=True)
class TagSet(Serializable):
    """OpenStreetMap features chosen by their tags, loaded as a table of their own: ``<osm name>_<name>_<type>``.

    ``tags`` lists the tags, any one of which puts a feature in the set: ``"amenity"`` (the key, any value),
    ``"amenity=cafe"`` or ``("amenity", "cafe")``. ``type`` is the geometry the table holds.
    """

    name: str
    type: Literal["points", "polylines", "polygons"]
    tags: Sequence[str | tuple[str, str]]

    def __post_init__(self) -> None:
        if not _TAG_SET_NAME.match(self.name):
            raise ValueError(
                f"TagSet name {self.name!r}: a lowercase letter, then up to 31 lowercase letters, digits or '_'"
            )
        if self.type not in ("points", "polylines", "polygons"):
            raise ValueError(f"TagSet type must be points, polylines or polygons, got {self.type!r}")
        if not 1 <= len(self.tags) <= 64:
            raise ValueError("TagSet takes from 1 to 64 tags")
        self.filters()

    def filters(self) -> list[dict[str, str]]:
        out = []
        for tag in self.tags:
            if isinstance(tag, str):
                key, _, value_ = tag.partition("=")
            else:
                key, value_ = tag
            if not _TAG_KEY.match(key):
                raise ValueError(f"TagSet {self.name!r}: {key!r} is not an OSM tag key")
            if len(value_) > 255:
                raise ValueError(f"TagSet {self.name!r}: the value of {key!r} is longer than 255 characters")
            out.append({"key": key, "value": value_} if value_ else {"key": key})
        return out

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "type": self.type, "tags": self.filters()}


@dataclass(frozen=True)
class OSM(Serializable):
    """OpenStreetMap layers for a named area or a box, from Overpass or from a PBF extract.

    Give ``area`` (a place name, geocoded) or ``bbox`` (``(west, south, east, north)`` in degrees). The tables are
    named ``<name>_<layer>``.
    """

    name: str
    layers: list[OsmLayer]
    area: str | None = None
    bbox: tuple[float, float, float, float] | None = None
    geocode_area: str | None = None
    areas: list[str] | None = None
    source: Literal["overpass", "pbf"] | None = None
    pbf_file_url: str | None = None
    workspace: str | None = None
    #: Features chosen by their tags, one table per set from Overpass or the local PBF.
    tag_sets: list[TagSet] | None = None
    #: Ask Overpass again instead of reading the answer the browser cached (for 24 hours).
    force_refresh: bool | None = None

    def __post_init__(self) -> None:
        if not self.layers and not self.tag_sets:
            raise ValueError("OSM requires at least one layer or tag set")
        if self.tag_sets:
            if len(self.tag_sets) > 8:
                raise ValueError("OSM takes at most 8 tag sets")
            names = [tag_set.name for tag_set in self.tag_sets]
            if len(set(names)) != len(names):
                raise ValueError("No two tag sets of an OSM source may share a name")
        if self.bbox is not None:
            if self.area is not None or self.geocode_area is not None or self.areas is not None:
                raise ValueError("OSM takes either bbox or area, not both")
            if len(self.bbox) != 4:
                raise ValueError("OSM bbox must be (west, south, east, north)")
        elif self.area is None:
            raise ValueError("OSM requires area or bbox")
        if self.areas is not None and not self.areas:
            raise ValueError("OSM areas must not be empty")
        if self.source == "pbf" and not self.pbf_file_url:
            raise ValueError("OSM with source='pbf' requires pbf_file_url")

    def layer_source(self, layer: OsmLayer) -> str:
        return f"{self.name}_{layer}"

    def tag_set_source(self, name: str) -> str:
        """The table of the tag set ``name``: ``<osm name>_<set name>_<type>``."""
        for tag_set in self.tag_sets or []:
            if tag_set.name == name:
                return f"{self.name}_{tag_set.name}_{tag_set.type}"
        raise KeyError(f"OSM {self.name!r} has no tag set {name!r}")

    def to_dict(self) -> dict[str, Any]:
        if self.bbox is not None:
            query_area: dict[str, Any] = {"bbox": list(self.bbox)}
        else:
            query_area = {
                "geocodeArea": self.geocode_area or self.area,
                "areas": list(self.areas) if self.areas is not None else [self.area],
            }
        out: dict[str, Any] = {
            "type": "osm",
            "outputTableName": self.name,
            "queryArea": query_area,
        }
        if self.layers:
            out["autoLoadLayers"] = {"layers": list(self.layers)}
        if self.tag_sets:
            out["tagSets"] = [tag_set.to_dict() for tag_set in self.tag_sets]
        if self.force_refresh is not None:
            out["forceRefresh"] = self.force_refresh
        if self.pbf_file_url:
            out["pbfFileUrl"] = self.pbf_file_url
        if self.workspace is not None:
            out["workspace"] = self.workspace
        return out


@dataclass(frozen=True)
class GeoJSON(Serializable):
    name: str
    url: str | None = None
    values: dict[str, Any] | None = None
    layer_type: LayerType | None = None
    coordinate_format: str | None = None
    workspace: str | None = None

    def __post_init__(self) -> None:
        exactly_one("GeoJSON", self.url, self.values, "url", "values")

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"type": "geojson", "outputTableName": self.name}
        if self.url is not None:
            out["geojsonFileUrl"] = self.url
        if self.values is not None:
            out["geojsonObject"] = self.values
        if self.layer_type is not None:
            out["layerType"] = self.layer_type
        if self.coordinate_format is not None:
            out["coordinateFormat"] = self.coordinate_format
        if self.workspace is not None:
            out["workspace"] = self.workspace
        return out

    @classmethod
    def from_geopandas(
        cls,
        name: str,
        gdf: Any,
        *,
        layer_type: LayerType | None = None,
        coordinate_format: str | None = None,
        workspace: str | None = None,
    ) -> "GeoJSON":
        """Create an inline GeoJSON source from a GeoDataFrame.

        The GeoDataFrame is reprojected to EPSG:4326 when its CRS is known and
        differs, and serialized through ``__geo_interface__``, so this works
        with geopandas without autark depending on it.

        @param name: Data source name referenced by views/transforms.
        @param gdf: A geopandas GeoDataFrame (or anything exposing
            ``__geo_interface__``; ``crs``/``to_crs`` are used when present).
        @param layer_type: Layer type; inferred from the geometries if omitted.
        @param coordinate_format: Coordinate format; defaults to EPSG:4326 when
            the CRS is known (after reprojection).
        @returns A GeoJSON data source with inline values.
        @example
        gdf = geopandas.read_file("neighborhoods.shp")
        source = ak.GeoJSON.from_geopandas("neighborhoods", gdf)
        """
        crs = getattr(gdf, "crs", None)
        if crs is not None:
            epsg = crs.to_epsg() if hasattr(crs, "to_epsg") else None
            if epsg != 4326 and callable(getattr(gdf, "to_crs", None)):
                gdf = gdf.to_crs(epsg=4326)
            if coordinate_format is None:
                coordinate_format = "EPSG:4326"

        geo = getattr(gdf, "__geo_interface__", None)
        if not isinstance(geo, Mapping):
            raise TypeError(
                f"from_geopandas expects an object with __geo_interface__, got {type(gdf).__name__}"
            )
        collection = _jsonable(geo)
        features = collection.get("features", [])
        if layer_type is None:
            layer_type = _infer_layer_type(features)
        return cls(
            name,
            values={"type": "FeatureCollection", "features": features},
            layer_type=layer_type,
            coordinate_format=coordinate_format,
            workspace=workspace,
        )

    @classmethod
    def from_dataframe(
        cls,
        name: str,
        df: Any,
        *,
        latitude: str,
        longitude: str,
        properties: Sequence[str] | None = None,
        coordinate_format: str = "EPSG:4326",
        workspace: str | None = None,
    ) -> "GeoJSON":
        """Create an inline points source from a DataFrame with lat/lng columns.

        Rows are converted into GeoJSON Point features (the runtime supports
        inline GeoJSON, unlike inline CSV). Works with pandas without autark
        depending on it.

        @param name: Data source name referenced by views/transforms.
        @param df: A pandas DataFrame (or anything with ``to_dict("records")``).
        @param latitude: Column holding latitudes.
        @param longitude: Column holding longitudes.
        @param properties: Columns to keep as feature properties; defaults to
            every column except the coordinate columns.
        @param coordinate_format: Coordinate format of the lat/lng values.
        @returns A GeoJSON data source with inline point features.
        @example
        df = pandas.read_csv("trees.csv")
        source = ak.GeoJSON.from_dataframe("trees", df, latitude="lat", longitude="lon")
        """
        to_dict = getattr(df, "to_dict", None)
        if not callable(to_dict):
            raise TypeError(
                f"from_dataframe expects an object with to_dict('records'), got {type(df).__name__}"
            )
        records = to_dict("records")

        features = []
        for row in records:
            if latitude not in row or longitude not in row:
                raise KeyError(
                    f"Row is missing coordinate column {latitude!r} or {longitude!r}"
                )
            keys = properties if properties is not None else [k for k in row if k not in (latitude, longitude)]
            features.append(
                {
                    "type": "Feature",
                    "properties": {str(key): _jsonable(row[key]) for key in keys},
                    "geometry": {
                        "type": "Point",
                        "coordinates": [_jsonable(row[longitude]), _jsonable(row[latitude])],
                    },
                }
            )
        return cls(
            name,
            values={"type": "FeatureCollection", "features": features},
            layer_type="points",
            coordinate_format=coordinate_format,
            workspace=workspace,
        )


#: The media type of a Parquet file, which a ``data:`` URL holding one names.
PARQUET_MEDIA_TYPE = "application/vnd.apache.parquet"


@dataclass(frozen=True)
class GeoParquet(Serializable):
    """A GeoParquet file, or a plain Parquet file, loaded as a table with its geometry.

    Give ``url``, a file autk-db fetches, or ``values``, the file's bytes, which the spec carries as a ``data:`` URL. The
    file's primary geometry column becomes the table's geometry, in the CRS its GeoParquet metadata names, and the other
    columns its attributes. ``coordinate_format`` is used only for a file whose metadata says its CRS is unknown, or a
    plain Parquet file; ``geometry_column`` reads another column of WKB as the geometry, and ``geometry`` (``latlng``)
    makes points from two coordinate columns. ``columns`` keeps those attribute columns, in that order.
    """

    name: str
    url: str | None = None
    values: bytes | None = None
    coordinate_format: str | None = None
    geometry_column: str | None = None
    geometry: LatLngGeometry | None = None
    columns: Sequence[str] | None = None
    workspace: str | None = None

    def __post_init__(self) -> None:
        exactly_one("GeoParquet", self.url, self.values, "url", "values")
        if self.geometry_column is not None and self.geometry is not None:
            raise ValueError("GeoParquet takes geometry_column or geometry, not both")
        if self.geometry is not None and not isinstance(self.geometry, LatLngGeometry):
            raise TypeError("GeoParquet geometry must be latlng(...); a WKB column is named with geometry_column")

    def to_dict(self) -> dict[str, Any]:
        if self.values is not None:
            url = f"data:{PARQUET_MEDIA_TYPE};base64,{base64.b64encode(bytes(self.values)).decode('ascii')}"
        else:
            url = self.url
        out: dict[str, Any] = {"type": "geoparquet", "outputTableName": self.name, "geoparquetFileUrl": url}
        if self.coordinate_format is not None:
            out["coordinateFormat"] = self.coordinate_format
        if self.geometry_column is not None:
            out["geometryColumn"] = self.geometry_column
        if self.geometry is not None:
            out["geometryColumns"] = self.geometry.to_dict()
        if self.columns is not None:
            out["columns"] = list(self.columns)
        if self.workspace is not None:
            out["workspace"] = self.workspace
        return out

    @classmethod
    def from_geopandas(
        cls,
        name: str,
        gdf: Any,
        *,
        columns: Sequence[str] | None = None,
        workspace: str | None = None,
    ) -> "GeoParquet":
        """Create an inline GeoParquet source from a GeoDataFrame.

        The frame is written as GeoParquet with ``to_parquet`` (geopandas with pyarrow), in its own CRS: autk-db
        reads the CRS from the file and transforms to the workspace's, so nothing is reprojected here. The index is
        not written; keep an identifier as a column. Rows keep their order, so positions in the widget's ``picked``
        and ``hidden`` are positions in ``gdf``. A frame without a CRS is written with its CRS unknown, which the
        loader refuses: set one with ``gdf.set_crs`` first.

        This is far smaller than ``GeoJSON.from_geopandas`` for many rows, and keeps column types (timestamps,
        integers) that GeoJSON flattens. The widget's ``feature_tooltip`` reads inline GeoJSON only, so it shows
        nothing for this source.

        @param name: Data source name referenced by views/transforms.
        @param gdf: A geopandas GeoDataFrame.
        @param columns: Attribute columns to keep, in this order; every column when omitted.
        @returns A GeoParquet data source with the file inline.
        @example
        frames = geopandas.read_parquet("frames.parquet")
        source = ak.GeoParquet.from_geopandas("frames", frames, columns=["frame_id", "heading_deg"])
        """
        if not callable(getattr(gdf, "to_parquet", None)) or not hasattr(gdf, "geometry"):
            raise TypeError(f"GeoParquet.from_geopandas expects a geopandas GeoDataFrame, got {type(gdf).__name__}")
        if getattr(gdf, "crs", None) is None:
            raise ValueError(
                f"GeoParquet source {name!r}: the GeoDataFrame has no CRS; set it with gdf.set_crs(...) first"
            )
        if columns is not None:
            geometry_name = gdf.geometry.name
            missing = [column for column in columns if column not in gdf.columns or column == geometry_name]
            if missing:
                raise KeyError(f"GeoParquet source {name!r}: not attribute columns of the frame: {missing}")
            gdf = gdf[[*columns, geometry_name]]
        buffer = io.BytesIO()
        gdf.to_parquet(buffer, index=False)
        return cls(name, values=buffer.getvalue(), workspace=workspace)


@dataclass(frozen=True)
class CSV(Serializable):
    name: str
    url: str | None = None
    values: list[list[Any]] | None = None
    delimiter: str | None = None
    geometry: LatLngGeometry | WktGeometry | None = None
    workspace: str | None = None

    def __post_init__(self) -> None:
        exactly_one("CSV", self.url, self.values, "url", "values")

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"type": "csv", "outputTableName": self.name}
        if self.url is not None:
            out["csvFileUrl"] = self.url
        if self.values is not None:
            out["csvObject"] = self.values
        if self.delimiter is not None:
            out["delimiter"] = self.delimiter
        if self.geometry is not None:
            out["geometryColumns"] = self.geometry.to_dict()
        if self.workspace is not None:
            out["workspace"] = self.workspace
        return out


@dataclass(frozen=True)
class JSON(Serializable):
    name: str
    url: str | None = None
    values: list[Any] | dict[str, Any] | None = None
    geometry: LatLngGeometry | WktGeometry | None = None
    workspace: str | None = None

    def __post_init__(self) -> None:
        exactly_one("JSON", self.url, self.values, "url", "values")

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"type": "json", "outputTableName": self.name}
        if self.url is not None:
            out["jsonFileUrl"] = self.url
        if self.values is not None:
            out["jsonObject"] = self.values if isinstance(self.values, list) else [self.values]
        if self.geometry is not None:
            out["geometryColumns"] = self.geometry.to_dict()
        if self.workspace is not None:
            out["workspace"] = self.workspace
        return out


@dataclass(frozen=True)
class GeoTIFF(Serializable):
    name: str
    url: str
    coordinate_format: str | None = None
    max_pixels: int | None = None
    resample_method: Literal["nearest", "bilinear"] | None = None
    workspace: str | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"type": "geotiff", "outputTableName": self.name, "geotiffFileUrl": self.url}
        if self.coordinate_format is not None:
            out["coordinateFormat"] = self.coordinate_format
        if self.max_pixels is not None:
            out["maxRasterCells"] = self.max_pixels
        if self.resample_method is not None:
            out["resampleMethod"] = self.resample_method
        if self.workspace is not None:
            out["workspace"] = self.workspace
        return out
