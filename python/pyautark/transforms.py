from __future__ import annotations

from dataclasses import dataclass, field as dataclass_field
from typing import Any, Literal, Mapping, Sequence

from ._serialise import Serializable, ref_name, to_plain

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

    def __post_init__(self) -> None:
        for item in self.group_by or []:
            if item.op == "collect":
                raise ValueError("Heatmap group_by does not support collect aggregation")
            if item.normalize:
                raise ValueError("Heatmap group_by does not support normalize (autk-db ignores it on heatmaps)")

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
        return out


@dataclass(frozen=True)
class Compute(Serializable):
    """A GPU pass, held as the UrbanSpec ``compute`` entry it produces."""

    spec: Mapping[str, Any]

    @property
    def output(self) -> str | None:
        """The table the pass writes, or ``None`` when it enriches its source in place."""
        return self.spec.get("outputTableName")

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
    ) -> "Compute":
        """A WGSL function run once per feature of ``source``.

        The results go to ``properties.compute.<column>``. Without ``output`` they are added to ``source`` itself; with
        it, they go to a new table of that name and ``source`` stays as it is.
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
