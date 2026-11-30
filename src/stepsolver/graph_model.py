"""Renderer-agnostic, versioned 2D/advanced graph scene dataclasses."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class Viewport:
    """Versioned rectangular graph viewport."""

    x_min: float
    x_max: float
    y_min: float
    y_max: float

    def __post_init__(self) -> None:
        if self.x_max <= self.x_min or self.y_max <= self.y_min:
            msg = "viewport bounds must satisfy x_min < x_max and y_min < y_max"
            raise ValueError(msg)


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphMarker:
    """Point marker on a graph scene (root, hole, endpoint, vertex, focus, intersection)."""

    kind: str
    x: float
    y: float
    exactness: str = "exact"
    analysis_ref: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphAnnotation:
    """Line or text overlay on a graph scene (e.g. asymptotes)."""

    kind: str
    x1: float | None = None
    y1: float | None = None
    x2: float | None = None
    y2: float | None = None
    label: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphSeries:
    """Ordered polyline segments sharing a semantic style key."""

    expression: str
    style_key: int
    segments: tuple[tuple[tuple[float, float], ...], ...]
    line_style: str = "solid"
    kind: str = "function"
    parameter_range: tuple[float, float] | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class RegionMask:
    """Sampled boolean grid mask for general 2D inequality regions."""

    x_min: float
    x_max: float
    y_min: float
    y_max: float
    rows: int
    cols: int
    cells: tuple[tuple[bool, ...], ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphRegion:
    """Shaded 2D inequality or feasible region with optional exact vertices."""

    expression: str
    style_key: int
    polygons: tuple[tuple[tuple[float, float], ...], ...] = ()
    mask_grid: RegionMask | None = None
    boundaries: tuple[GraphSeries, ...] = ()
    vertices: tuple[tuple[float, float], ...] = ()
    exact_vertices: tuple[tuple[str, str], ...] = ()
    is_bounded: bool | None = None
    is_empty: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class NumberLineInterval:
    """One interval on a 1D number line (None denotes unbounded infinity)."""

    start: float | None
    end: float | None
    start_closed: bool
    end_closed: bool
    label: str


@dataclass(frozen=True, slots=True, kw_only=True)
class NumberLineScene:
    """1D inequality solution representation on a number line."""

    variable: str
    expression: str
    intervals: tuple[NumberLineInterval, ...]
    markers: tuple[GraphMarker, ...]

    def to_payload(self) -> dict[str, object]:
        """Serialize NumberLineScene into a versioned JSON dictionary."""
        from dataclasses import asdict
        from typing import cast

        from stepsolver.schemas import SCHEMA_VERSION, sanitize_json_value

        data = cast("dict[str, object]", sanitize_json_value(asdict(self)))
        data["schema_version"] = SCHEMA_VERSION
        data["scene_kind"] = "number_line"
        data["version"] = SCHEMA_VERSION
        return data


@dataclass(frozen=True, slots=True, kw_only=True)
class DirectionFieldVector:
    """Single slope segment centered at (x, y) for dy/dx = f(x, y)."""

    x: float
    y: float
    dx: float
    dy: float
    slope: float | None


@dataclass(frozen=True, slots=True, kw_only=True)
class DirectionField:
    """Grid of slope vectors representing a first-order ODE direction field."""

    expression: str
    vectors: tuple[DirectionFieldVector, ...]
    rows: int
    cols: int


@dataclass(frozen=True, slots=True, kw_only=True)
class ConicInfo:
    """Identified conic section metadata from the general quadratic equation."""

    kind: str
    general_coefficients: tuple[float, ...]
    discriminant: float
    rotation_radians: float
    standard_form: str
    center: tuple[float, float] | None
    vertices: tuple[tuple[float, float], ...]
    foci: tuple[tuple[float, float], ...]
    eccentricity: float | None
    asymptotes: tuple[str, ...]
    semi_axes: tuple[float, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class SurfaceGrid:
    """Sampled 3D surface grid z = f(x, y) over a rectangular domain."""

    expression: str
    x_values: tuple[float, ...]
    y_values: tuple[float, ...]
    z_values: tuple[tuple[float | None, ...], ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class QuadricInfo:
    """Classified 3D quadric surface metadata."""

    kind: str
    expression: str
    eigenvalues: tuple[float, ...]
    center: tuple[float, float, float] | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class VectorArrow:
    """Directed vector or projection segment in 2D or 3D scene space."""

    label: str
    tail: tuple[float, ...]
    head: tuple[float, ...]
    style_key: int = 0
    kind: str = "vector"
    dashed: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class VectorSceneData:
    """Structured vector overlay containing arrows, component guides, and projections."""

    dimension: int
    arrows: tuple[VectorArrow, ...]
    components: tuple[VectorArrow, ...] = ()
    projection_segments: tuple[VectorArrow, ...] = ()
    right_angle_markers: tuple[
        tuple[tuple[float, ...], tuple[float, ...], tuple[float, ...]], ...
    ] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class GeometryPoint:
    """Labeled 2D geometric vertex or key construction point."""

    label: str
    x: float
    y: float


@dataclass(frozen=True, slots=True, kw_only=True)
class GeometrySegment:
    """Edge, altitude, chord, radius, or auxiliary segment between two 2D points."""

    start_label: str
    end_label: str
    p1: tuple[float, float]
    p2: tuple[float, float]
    length_label: str | None = None
    dashed: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class GeometryArc:
    """Circular arc in a constructed geometric diagram."""

    center: tuple[float, float]
    radius: float
    start_angle_deg: float
    end_angle_deg: float
    label: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class GeometryAngleMark:
    """Interior or right-angle marker at a geometric vertex."""

    vertex_label: str
    vertex: tuple[float, float]
    arm1_deg: float
    arm2_deg: float
    is_right_angle: bool = False
    label: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class ConstructionStep:
    """Ordered animation step for constructing a geometric figure (used in Part 25)."""

    step_index: int
    action: str
    target: str
    description: str


@dataclass(frozen=True, slots=True, kw_only=True)
class GeometryScene:
    """Deterministic diagram data constructed from typed geometry givens."""

    shape: str
    points: tuple[GeometryPoint, ...]
    segments: tuple[GeometrySegment, ...]
    arcs: tuple[GeometryArc, ...] = ()
    angle_marks: tuple[GeometryAngleMark, ...] = ()
    construction: tuple[ConstructionStep, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphScene:
    """Renderer-neutral graph scene with versioned JSON support."""

    version: int
    viewport: Viewport
    series: tuple[GraphSeries, ...]
    markers: tuple[GraphMarker, ...]
    annotations: tuple[GraphAnnotation, ...]
    scene_kind: str = "function"
    regions: tuple[GraphRegion, ...] = ()
    number_line: NumberLineScene | None = None
    direction_field: DirectionField | None = None
    conic: ConicInfo | None = None
    parameters: tuple[tuple[str, float], ...] = ()
    surface_grid: SurfaceGrid | None = None
    quadric: QuadricInfo | None = None
    vector_scene: VectorSceneData | None = None
    geometry_scene: GeometryScene | None = None

    def to_payload(self) -> dict[str, object]:
        """Serialize GraphScene into a versioned JSON dictionary without NaN/Infinity."""
        from dataclasses import asdict
        from typing import cast

        from stepsolver.schemas import sanitize_json_value

        data = cast("dict[str, object]", sanitize_json_value(asdict(self)))
        data["schema_version"] = self.version
        return data
