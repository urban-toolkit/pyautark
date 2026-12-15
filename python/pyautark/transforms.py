from __future__ import annotations

from dataclasses import dataclass, field as dataclass_field
from typing import Any, Literal, Mapping, Sequence

import re

from ._serialise import Serializable, exactly_one, ref_name, to_plain
from .data import _jsonable

AggregationOp = Literal["count", "sum", "avg", "min", "max", "weighted", "collect"]
HeatmapAggregationOp = Literal["count", "sum", "avg", "min", "max", "weighted"]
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
Phase = Literal["compute"]


def _phase(where: str, after: str | None, out: dict[str, Any]) -> None:
    """Writes ``after``: ``'compute'`` runs the source once every compute pass has run, reading what they wrote back."""
    if after is None:
        return
    if after != "compute":
        raise ValueError(f"{where}: after must be 'compute', got {after!r}")
    out["after"] = after


RenderLayerType = Literal[
    "surface",
    "parks",
    "water",
    "roads",
    "buildings",
    "points",
    "polygons",
    "polylines",
]


@dataclass(frozen=True)
class Near(Serializable):
    distance: float
    use_centroid: bool | None = dataclass_field(default=None, metadata={"json": "useCentroid"})

    def __post_init__(self) -> None:
        if self.distance <= 0:
            raise ValueError("Near distance must be greater than zero")


@dataclass(frozen=True)
class Aggregation(Serializable):
    column: str
    op: AggregationOp
    normalize: bool | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"column": self.column, "aggregateFn": self.op}
        if self.normalize is not None:
            out["normalize"] = self.normalize
        return out


def count(column: str = "*", normalize: bool | None = None) -> Aggregation:
    return Aggregation(column=column, op="count", normalize=normalize)


def total(column: str, normalize: bool | None = None) -> Aggregation:
    return Aggregation(column=column, op="sum", normalize=normalize)


def sum(column: str, normalize: bool | None = None) -> Aggregation:
    return total(column=column, normalize=normalize)


def avg(column: str, normalize: bool | None = None) -> Aggregation:
    return Aggregation(column=column, op="avg", normalize=normalize)


def minimum(column: str, normalize: bool | None = None) -> Aggregation:
    return Aggregation(column=column, op="min", normalize=normalize)


def min(column: str, normalize: bool | None = None) -> Aggregation:
    return minimum(column=column, normalize=normalize)


def maximum(column: str, normalize: bool | None = None) -> Aggregation:
    return Aggregation(column=column, op="max", normalize=normalize)


def max(column: str, normalize: bool | None = None) -> Aggregation:
    return maximum(column=column, normalize=normalize)


def weighted(column: str, normalize: bool | None = None) -> Aggregation:
    return Aggregation(column=column, op="weighted", normalize=normalize)


def collect(column: str, normalize: bool | None = None) -> Aggregation:
    return Aggregation(column=column, op="collect", normalize=normalize)


@dataclass(frozen=True)
class SpatialJoin(Serializable):
    """Joins the rows of ``join`` onto ``root``. The result replaces the root table (UrbanSpec ``join``)."""

    root: object
    join: object
    near: Near | None = None
    group_by: list[Aggregation] | None = dataclass_field(default=None, metadata={"json": "groupBy"})
    workspace: str | None = None
    #: ``"compute"`` runs the join after the compute passes, on the tables they kept with ``write_back``.
    after: Phase | None = None

    def inputs(self) -> list[str]:
        return [ref_name(self.root), ref_name(self.join)]

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"type": "join", "dataRef": ref_name(self.root), "joinDataRef": ref_name(self.join)}
        if self.near is not None:
            out["near"] = self.near.to_dict()
        if self.group_by:
            out["groupBy"] = [item.to_dict() for item in self.group_by]
        if self.workspace is not None:
            out["workspace"] = self.workspace
        _phase("SpatialJoin", self.after, out)
        return out


@dataclass(frozen=True)
class HeatmapGrid(Serializable):
    rows: int
    columns: int

    def __post_init__(self) -> None:
        if self.rows < 1 or self.columns < 1:
            raise ValueError("Heatmap grid rows and columns must be greater than zero")


@dataclass(frozen=True)
class Heatmap(Serializable):
    """Aggregates the rows of ``source`` onto a grid, producing the raster table ``output`` (UrbanSpec ``heatmap``)."""

    source: object
    output: str
    near: Near
    grid: HeatmapGrid | Mapping[str, int]
    group_by: list[Aggregation] | None = dataclass_field(default=None, metadata={"json": "groupBy"})
    workspace: str | None = None
    #: ``"compute"`` builds the heatmap after the compute passes, on the tables they kept with ``write_back``.
    after: Phase | None = None
    #: Gaussian standard deviation in grid cells, applied after aggregation and normalization.
    #: Omit or pass zero to leave the bands unsmoothed.
    smoothing_sigma: float | None = None

    def __post_init__(self) -> None:
        sigma = self.smoothing_sigma
        if sigma is not None and (
            isinstance(sigma, bool) or not isinstance(sigma, (int, float)) or not 0 <= sigma <= 32
        ):
            raise ValueError("Heatmap smoothing_sigma must be a finite number between 0 and 32 grid cells")
        # ``normalize=True`` rescales a band from 0 to 1 across the cells; autk-db names it ``<label>_norm``.
        for item in self.group_by or []:
            if item.op == "collect":
                raise ValueError("Heatmap group_by does not support collect aggregation")

    def inputs(self) -> list[str]:
        return [ref_name(self.source)]

    def to_dict(self) -> dict[str, Any]:
        grid = to_plain(self.grid)
        if not isinstance(grid, dict):
            raise TypeError("Heatmap grid must serialize to an object")
        out: dict[str, Any] = {
            "type": "heatmap",
            "outputTableName": self.output,
            "joinDataRef": ref_name(self.source),
            "near": self.near.to_dict(),
            "grid": grid,
        }
        if self.group_by:
            out["groupBy"] = [item.to_dict() for item in self.group_by]
        if self.workspace is not None:
            out["workspace"] = self.workspace
        if self.smoothing_sigma is not None:
            out["smoothingSigma"] = self.smoothing_sigma
        _phase("Heatmap", self.after, out)
        return out


_SQL_WRITES = re.compile(r"\b(insert|update|delete|create|alter|drop|truncate|replace)\b", re.IGNORECASE)


@dataclass(frozen=True)
class Sql(Serializable):
    """A table made by a DuckDB ``SELECT`` (or ``WITH ... SELECT``) over the tables of its workspace, by name.

    With ``layer_type`` a map can draw it, from the query's ``geometry`` column; without, plots read its rows. autk-db
    refuses any other statement, and any query where ``insert``, ``update``, ``delete``, ``create``, ``alter``,
    ``drop``, ``truncate`` or ``replace`` appears as a word, even in a string: so does this class, when it is built.
    """

    name: str
    query: str
    layer_type: LayerType | None = None
    workspace: str | None = None
    after: Phase | None = None

    def __post_init__(self) -> None:
        if not self.query.strip():
            raise ValueError("Sql query must not be empty")
        word = _SQL_WRITES.search(self.query)
        if word:
            raise ValueError(f"Sql query: autk-db refuses a query with the word {word.group(1).lower()!r}, even inside a string")

    def inputs(self) -> list[str]:
        return []  # the query names its tables; they are not parsed

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"type": "sql", "outputTableName": self.name, "query": self.query}
        if self.layer_type is not None:
            out["layerType"] = self.layer_type
        if self.workspace is not None:
            out["workspace"] = self.workspace
        _phase("Sql", self.after, out)
        return out


@dataclass(frozen=True)
class Update(Serializable):
    """Changes the rows of ``table``: ``strategy='replace'`` swaps them all for the given rows; ``'update'`` changes the
    rows whose ``id_column`` value a given row has.

    ``rows`` are the rows of a table without a geometry (a list of dicts, or a DataFrame); ``features`` those of a table
    with one (a GeoJSON FeatureCollection, a list of features, or anything with ``__geo_interface__``). Their
    coordinates are stored as given, so they must be in the CRS of the table's workspace (``EPSG:3395`` unless a
    :class:`~pyautark.Workspace` says otherwise). ``id_column`` names a column, a ``properties.<name>`` of a feature, or
    the feature id (``geojson_id`` on a GeoJSON layer, ``id`` on an OpenStreetMap one).
    """

    table: object
    strategy: Literal["replace", "update"]
    rows: Any = None
    features: Any = None
    id_column: str | None = None
    workspace: str | None = None
    after: Phase | None = None

    def __post_init__(self) -> None:
        exactly_one("Update", self.rows, self.features, "rows", "features")
        if self.strategy not in ("replace", "update"):
            raise ValueError(f"Update strategy must be 'replace' or 'update', got {self.strategy!r}")
        if self.strategy == "update" and not self.id_column:
            raise ValueError("Update with strategy='update' needs id_column, the column that matches the rows")
        if self.strategy == "replace" and self.id_column is not None:
            raise ValueError("Update with strategy='replace' takes no id_column: it swaps every row")

    def inputs(self) -> list[str]:
        return [ref_name(self.table)]

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"type": "update", "dataRef": ref_name(self.table), "strategy": self.strategy}
        if self.rows is not None:
            rows = self.rows.to_dict("records") if callable(getattr(self.rows, "to_dict", None)) else self.rows
            rows = _jsonable(list(rows))
            if not rows or not all(isinstance(row, dict) for row in rows):
                raise ValueError("Update rows must be a non-empty list of dicts")
            out["jsonObject"] = rows
        else:
            features = getattr(self.features, "__geo_interface__", self.features)
            if isinstance(features, Mapping):
                features = features.get("features", [])
            out["geojsonObject"] = {"type": "FeatureCollection", "features": _jsonable(list(features))}
        if self.id_column is not None:
            out["idColumn"] = self.id_column
        if self.workspace is not None:
            out["workspace"] = self.workspace
        _phase("Update", self.after, out)
        return out


@dataclass(frozen=True)
class Drop(Serializable):
    """Removes ``table`` from its workspace."""

    table: object
    workspace: str | None = None
    after: Phase | None = None

    def inputs(self) -> list[str]:
        return [ref_name(self.table)]

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"type": "drop", "dataRef": ref_name(self.table)}
        if self.workspace is not None:
            out["workspace"] = self.workspace
        _phase("Drop", self.after, out)
        return out


@dataclass(frozen=True)
class Compute(Serializable):
    """A GPU pass, held as the UrbanSpec ``compute`` entry it produces."""

    spec: Mapping[str, Any]

    @property
    def output(self) -> str | None:
        """The table the pass writes, or ``None`` when it enriches its source in place."""
        return self.spec.get("outputTableName")

    @property
    def writes(self) -> str:
        """The table the pass writes: its output, else its source."""
        return str(self.spec.get("outputTableName") or self.spec["dataRef"])

    @property
    def write_back(self) -> bool:
        """Whether the pass keeps its result in autk-db, for the sources that run ``after='compute'``."""
        return bool(self.spec.get("writeBack"))

    @staticmethod
    def gpgpu(
        source: object,
        *,
        output: str | None = None,
        variable_mapping: Mapping[str, str],
        wgsl_body: str | Sequence[str],
        result_field: str | None = None,
        output_columns: Sequence[str] | None = None,
        layer_type: LayerType | None = None,
        attribute_arrays: Mapping[str, int] | None = None,
        attribute_matrices: Mapping[str, Mapping[str, int | str]] | None = None,
        uniforms: Mapping[str, Any] | None = None,
        uniform_arrays: Mapping[str, Sequence[float]] | None = None,
        uniform_matrices: Mapping[str, Mapping[str, Any]] | None = None,
        workspace: str | None = None,
        write_back: bool | None = None,
    ) -> "Compute":
        """A WGSL function run once per feature of ``source``.

        The results go to ``properties.compute.<column>``. Without ``output`` they are added to ``source`` itself; with
        it, they go to a new table of that name and ``source`` stays as it is. ``write_back=True`` also keeps the result
        in autk-db, so sources with ``after='compute'`` (a join, a heatmap, :class:`Sql`, :class:`Update`) read it.
        """
        if not variable_mapping:
            raise ValueError("Compute.gpgpu requires at least one variable mapping")
        if not (wgsl_body.strip() if isinstance(wgsl_body, str) else "".join(wgsl_body).strip()):
            raise ValueError("Compute.gpgpu requires a WGSL body")
        if (result_field is None) == (output_columns is None):
            raise ValueError("Compute.gpgpu requires exactly one of result_field or output_columns")

        source_name = ref_name(source)
        spec: dict[str, Any] = {
            "dataRef": source_name,
            "attributes": dict(variable_mapping),
            "wgslFunction": wgsl_body if isinstance(wgsl_body, str) else list(wgsl_body),
        }
        optional = {
            "workspace": workspace,
            "outputTableName": output if output != source_name else None,
            "layerType": layer_type if output not in (None, source_name) else None,
            "attributeArrays": dict(attribute_arrays) if attribute_arrays is not None else None,
            "attributeMatrices": dict(attribute_matrices) if attribute_matrices is not None else None,
            "uniforms": dict(uniforms) if uniforms is not None else None,
            "uniformArrays": {key: list(value) for key, value in uniform_arrays.items()} if uniform_arrays is not None else None,
            "uniformMatrices": dict(uniform_matrices) if uniform_matrices is not None else None,
            "outputColumnName": result_field,
            "outputColumns": list(output_columns) if output_columns is not None else None,
            "writeBack": write_back,
        }
        spec.update({key: value for key, value in optional.items() if value is not None})
        return Compute(spec)

    @staticmethod
    def render(
        *,
        output: str,
        layers: Sequence[Mapping[str, Any]],
        viewpoints: Mapping[str, Any],
        aggregation: Mapping[str, Any],
        layer_type: LayerType | None = None,
        camera: Mapping[str, Any] | None = None,
        tile_size: int | None = None,
        workspace: str | None = None,
        write_back: bool | None = None,
    ) -> "Compute":
        """Render-based visibility metrics from each viewpoint, as a copy of the viewpoints table named ``output``.

        ``layers`` and ``viewpoints`` name their tables with ``source``.
        """
        if not layers:
            raise ValueError("Compute.render requires at least one layer")
        if tile_size is not None and (tile_size < 8 or tile_size % 8 != 0):
            raise ValueError("Compute.render tile_size must be a multiple of 8")

        def table_ref(entry: Mapping[str, Any]) -> dict[str, Any]:
            renamed = {("dataRef" if key == "source" else key): value for key, value in entry.items()}
            if "source" in entry:
                renamed["dataRef"] = ref_name(entry["source"])
            return renamed

        spec: dict[str, Any] = {
            "type": "render",
            "outputTableName": output,
            "layers": [table_ref(layer) for layer in layers],
            "viewpoints": table_ref(viewpoints),
            "aggregation": dict(aggregation),
        }
        optional = {
            "workspace": workspace,
            "layerType": layer_type,
            "camera": dict(camera) if camera is not None else None,
            "tileSize": tile_size,
            "writeBack": write_back,
        }
        spec.update({key: value for key, value in optional.items() if value is not None})
        return Compute(spec)

    @staticmethod
    def windows(
        source: object,
        *,
        output: str,
        floors: int,
        layer_type: LayerType | None = None,
        workspace: str | None = None,
        write_back: bool | None = None,
    ) -> "Compute":
        """Places windows on the facades of a buildings table, ``floors`` rows of them up each building, as the points
        table ``output``: viewpoints for :meth:`render`."""
        if floors < 1:
            raise ValueError("Compute.windows floors must be at least 1")
        spec: dict[str, Any] = {"type": "windows", "dataRef": ref_name(source), "floors": floors, "outputTableName": output}
        optional = {"layerType": layer_type, "workspace": workspace, "writeBack": write_back}
        spec.update({key: value for key, value in optional.items() if value is not None})
        return Compute(spec)

    @staticmethod
    def clusters(
        source: object,
        *,
        result_field: str,
        output: str | None = None,
        layer_type: LayerType | None = None,
        workspace: str | None = None,
        write_back: bool | None = None,
    ) -> "Compute":
        """Clusters the rows of ``source``, writing each row's cluster id to ``result_field``; in place, or in a new
        table ``output``."""
        source_name = ref_name(source)
        spec: dict[str, Any] = {"type": "clusters", "dataRef": source_name, "outputColumnName": result_field}
        optional = {
            "outputTableName": output if output != source_name else None,
            "layerType": layer_type if output not in (None, source_name) else None,
            "workspace": workspace,
            "writeBack": write_back,
        }
        spec.update({key: value for key, value in optional.items() if value is not None})
        return Compute(spec)

    def inputs(self) -> list[str]:
        if self.spec.get("type") == "render":
            return [layer["dataRef"] for layer in self.spec["layers"]] + [self.spec["viewpoints"]["dataRef"]]
        return [self.spec["dataRef"]]

    def to_dict(self) -> dict[str, Any]:
        plain = to_plain(self.spec)
        assert isinstance(plain, dict)
        return plain
