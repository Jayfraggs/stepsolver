# Graph Scene Format (`version: 1`)

StepSolver's graph engine emits renderer-neutral, immutable, JSON-serializable scene descriptors. UI layers draw from these structures without parsing math text or embedding symbolic algebra logic.

## Serialization guarantees

- **Schema version:** `version = 1`.
- **Determinism:** `graph_scene_json(scene)` serializes with `sort_keys=True` and compact separators (`(",", ":")`). Identical inputs produce byte-identical JSON.
- **No `NaN` or `Infinity`:** `graph_scene_json` enforces `allow_nan=False`. Unbounded number-line endpoints use `null` (`None` in Python); undefined surface grid samples use `null`.
- **No SymPy objects:** All fields use plain Python primitives, tuples, and StepSolver frozen dataclasses.
- **Round-trip:** `graph_scene_from_json(graph_scene_json(scene)) == scene`.

---

## `GraphScene`

Top-level scene container returned by `Solver.graph(...)` and specialized graphing APIs.

| Field | Type | Default | Description |
|---|---|---|---|
| `version` | `int` | required (`1`) | Scene schema version. |
| `viewport` | `Viewport` | required | Rectangular Cartesian bounds (`x_min < x_max`, `y_min < y_max`). |
| `series` | `tuple[GraphSeries, ...]` | required | Ordered curves/boundaries/lines to stroke. |
| `markers` | `tuple[GraphMarker, ...]` | required | Point features (holes, endpoints, vertices, foci, centers, roots, complex points). |
| `annotations` | `tuple[GraphAnnotation, ...]` | required | Auxiliary overlays (asymptotes, axis labels). |
| `scene_kind` | `str` | `"function"` | Scene classification (see Scene Types below). |
| `regions` | `tuple[GraphRegion, ...]` | `()` | Shaded 2D inequality or linear-programming feasible regions. |
| `number_line` | `NumberLineScene \| None` | `None` | 1D inequality intervals and endpoint markers. |
| `direction_field` | `DirectionField \| None` | `None` | Slope-segment grid for first-order ODEs `dy/dx = f(x, y)`. |
| `conic` | `ConicInfo \| None` | `None` | Identified conic classification and geometric invariants. |
| `parameters` | `tuple[tuple[str, float], ...]` | `()` | Sorted `(name, value)` slider bindings active for this scene. |
| `surface_grid` | `SurfaceGrid \| None` | `None` | Optional 3D `z = f(x, y)` grid samples. |
| `quadric` | `QuadricInfo \| None` | `None` | Optional 3D quadric surface classification. |
| `vector_scene` | `VectorSceneData \| None` | `None` | Optional 2D/3D vector arrows, components, and projections. |
| `geometry_scene` | `GeometryScene \| None` | `None` | Constructed points, segments, arcs, angle marks, and animation steps. |

### `scene_kind` values

| `scene_kind` | Produced by | Primary payload fields |
|---|---|---|
| `"function"` | `graph_scene` / `Solver.graph` | `series`, `markers` |
| `"implicit"` | `graph_implicit` / `Solver.graph_implicit` | `series` (`kind="implicit"`) |
| `"region"` | `graph_region` / `Solver.graph_region` / `Solver.graph_feasible_region` | `regions`, `series` (`kind="boundary"`), `markers` (`vertex` + optimal `extremum`), `annotations` (`z* = ...`) |
| `"number_line"` | `graph_number_line` / `Solver.graph_number_line` | `number_line`, `series` (`kind="number_line"`), `markers` |
| `"piecewise"` | `graph_piecewise` / `Solver.graph_piecewise` | `series` (`kind="piecewise"`), `markers` (`open_endpoint`/`closed_endpoint`) |
| `"parametric"` | `graph_parametric` / `Solver.graph_parametric` | `series` (`kind="parametric"`, `parameter_range`) |
| `"polar"` | `graph_polar` / `Solver.graph_polar` | `series` (`kind="polar"`, `parameter_range`) |
| `"conic"` | `graph_conic` / `Solver.graph_conic` | `conic`, `series`, `markers`, `annotations` |
| `"parametric_slider"` | `CompiledParametricGraph.recompute` | `series`, `markers`, `parameters` |
| `"transformation"` | `transformation_keyframes` | `series`, `parameters` |
| `"direction_field"` | `graph_direction_field` / `Solver.graph_direction_field` | `direction_field`, `series` (`kind="direction_field"`) |
| `"complex_plane"` | `graph_complex_plane` / `Solver.graph_complex_plane` | `markers` (`complex_point`), `series`, `annotations` |
| `"vectors"` | `graph_vectors` / `graph_vector_projection` | `vector_scene`, `markers`, `annotations` |
| `"coordinate_geometry"` | `graph_coordinate_geometry` | `series` (`circle`/`line`/`segment`), `markers` |
| `"geometry"` | `construct_*_scene` | `geometry_scene`, `markers`, `annotations` |

---

## Core Geometry & Series Types

### `Viewport`
- `x_min: float`, `x_max: float`, `y_min: float`, `y_max: float`.

### `GraphSeries`
| Field | Type | Default | Description |
|---|---|---|---|
| `expression` | `str` | required | Display/source expression for the curve or boundary. |
| `style_key` | `int` | required | Zero-based semantic style index (renderers map to palette colors). |
| `segments` | `tuple[tuple[tuple[float, float], ...], ...]` | required | Discontinuity-safe polyline segments of `(x, y)` pairs. |
| `line_style` | `str` | `"solid"` | `"solid"` or `"dashed"` (used for strict `<`/`>` inequality boundaries and asymptotes). |
| `kind` | `str` | `"function"` | `"function"`, `"implicit"`, `"boundary"`, `"number_line"`, `"piecewise"`, `"parametric"`, `"polar"`, `"conic"`, `"asymptote"`, `"direction_field"`, `"complex_plane"`, `"complex_modulus"`. |
| `parameter_range` | `tuple[float, float] \| None` | `None` | Explicit `(t_min, t_max)` or `(theta_min, theta_max)` for parametric/polar curves. |

### `GraphMarker`
| Field | Type | Default | Description |
|---|---|---|---|
| `kind` | `str` | required | `"hole"`, `"open_endpoint"`, `"closed_endpoint"`, `"vertex"`, `"focus"`, `"center"`, `"root"`, `"intersection"`, `"extremum"`, `"complex_point"`. |
| `x` | `float` | required | Horizontal coordinate. |
| `y` | `float` | required | Vertical coordinate. |
| `exactness` | `str` | `"exact"` | `"exact"` or `"approximate"`. |
| `analysis_ref` | `str \| None` | `None` | Optional link back to analysis or branch id. |

### `GraphAnnotation`
| Field | Type | Default | Description |
|---|---|---|---|
| `kind` | `str` | required | `"asymptote"`, `"axis_label"`, or overlay descriptor. |
| `x1`, `y1`, `x2`, `y2` | `float \| None` | `None` | World coordinates for line/label placement. |
| `label` | `str \| None` | `None` | Human-readable formula or axis label. |

---

## Regions & Number-Line Types

### `GraphRegion`
| Field | Type | Default | Description |
|---|---|---|---|
| `expression` | `str` | required | Combined inequality/system string. |
| `style_key` | `int` | required | Semantic region index. |
| `polygons` | `tuple[tuple[tuple[float, float], ...], ...]` | `()` | Viewport-clipped closed `(x, y)` polygons representing the shaded region. |
| `mask_grid` | `RegionMask \| None` | `None` | Boolean grid mask for general nonlinear inequality systems. |
| `boundaries` | `tuple[GraphSeries, ...]` | `()` | Boundary lines/curves (`line_style="solid"` for `<=`/`>=`, `"dashed"` for `<`/`>`). |
| `vertices` | `tuple[tuple[float, float], ...]` | `()` | Floating-point vertices of a linear feasible polyhedron (when linear). |
| `exact_vertices` | `tuple[tuple[str, str], ...]` | `()` | Exact rational string pairs `(Fraction.__str__, Fraction.__str__)` for LP/linear systems. |
| `is_bounded` | `bool \| None` | `None` | `True` when a linear feasible system is bounded, `False` when unbounded, `None` for nonlinear masks. |
| `is_empty` | `bool` | `False` | `True` when the inequality system is infeasible/empty. |

### `RegionMask`
- `x_min`, `x_max`, `y_min`, `y_max: float`
- `rows: int`, `cols: int`
- `cells: tuple[tuple[bool, ...], ...]` — `rows × cols` membership flags evaluated at cell centers.

### `NumberLineScene` & `NumberLineInterval`
- `NumberLineScene`: `variable: str`, `expression: str`, `intervals: tuple[NumberLineInterval, ...]`, `markers: tuple[GraphMarker, ...]`.
- `NumberLineInterval`: `start: float | None`, `end: float | None` (`None` means `±∞`), `start_closed: bool`, `end_closed: bool`, `label: str`.

---

## Conics, ODE Direction Fields, Parameters, and Stretch Types

### `ConicInfo`
| Field | Type | Description |
|---|---|---|
| `kind` | `str` | `"circle"`, `"ellipse"`, `"parabola"`, `"hyperbola"`, `"degenerate_lines"`, `"degenerate_point"`, `"degenerate_empty"`. |
| `general_coefficients` | `tuple[float, ...]` | `(A, B, C, D, E, F)` for `Ax^2 + Bxy + Cy^2 + Dx + Ey + F = 0`. |
| `discriminant` | `float` | `B^2 - 4AC`. |
| `rotation_radians` | `float` | Rotation angle `θ = 0.5 * atan2(B, A - C)` eliminating the `xy` term. |
| `standard_form` | `str` | Canonical shifted/rotated equation string. |
| `center` | `tuple[float, float] \| None` | Center `(h, k)` for central conics; `None` for parabolas. |
| `vertices` | `tuple[tuple[float, float], ...]` | Major-axis vertices (or single vertex for parabolas). |
| `foci` | `tuple[tuple[float, float], ...]` | Focal coordinates. |
| `eccentricity` | `float \| None` | `0` (circle), `(0, 1)` (ellipse), `1` (parabola), `> 1` (hyperbola), or `None` (degenerate). |
| `asymptotes` | `tuple[str, ...]` | Linear equation strings for hyperbola asymptotes / degenerate lines. |
| `semi_axes` | `tuple[float, ...]` | `(a, b)` for ellipse/hyperbola, `(r, r)` for circle, `(p,)` for parabola. |

### `DirectionField` & `DirectionFieldVector`
- `DirectionField`: `expression: str`, `vectors: tuple[DirectionFieldVector, ...]`, `rows: int`, `cols: int`.
- `DirectionFieldVector`: `x: float`, `y: float`, `dx: float`, `dy: float`, `slope: float | None` (`None` for vertical slopes).

### Parameter Sliders & Transformation Keyframes (`graph_params.py`)
- `ParameterSpec`: `name: str`, `value: float`, `min_value: float`, `max_value: float`, `step: float = 0.1`.
- `ParameterSet`: `specs: tuple[ParameterSpec, ...]` with `.values()`, `.with_value(name, value)`, `.with_values(updates)`, `.sweep(name, steps=...)`.
- `CompiledParametricGraph`: pre-compiles the AST once; `.recompute(params, viewport=...)` returns a `GraphScene` with updated `series`, `parameters`, and tracked `vertex` markers without re-parsing.
- `ScenePair`: `before: GraphScene`, `after: GraphScene`, `transformation: str`, `parameters_before`, `parameters_after`.
- `GraphKeyframe`: `index: int`, `t: float` (0.0 to 1.0), `parameters: tuple[tuple[str, float], ...]`, `scene: GraphScene`, `transformation: str`.

### Stretch Types (`SurfaceGrid` & `QuadricInfo`)
- `SurfaceGrid`: `expression: str`, `x_values: tuple[float, ...]`, `y_values: tuple[float, ...]`, `z_values: tuple[tuple[float | None, ...], ...]`.
- `QuadricInfo`: `kind: str` (`"ellipsoid"`, `"hyperboloid_one_sheet"`, `"hyperboloid_two_sheets"`, `"elliptic_paraboloid"`, `"hyperbolic_paraboloid"`, `"elliptic_cone"`, `"elliptic_cylinder"`, `"hyperbolic_cylinder"`, `"parabolic_cylinder"`, ...), `expression: str`, `eigenvalues: tuple[float, ...]`, `center: tuple[float, float, float] | None`.

### Vector Scene Types (`VectorArrow` & `VectorSceneData`)
- `VectorArrow`: `label: str`, `tail: tuple[float, ...]`, `head: tuple[float, ...]`, `style_key: int = 0`, `kind: str = "vector"` (`"vector"`, `"projection"`, `"rejection"`, `"component_x"`, `"component_y"`, `"component_z"`), `dashed: bool = False`.
- `VectorSceneData`: `dimension: int` (`2` or `3`), `arrows: tuple[VectorArrow, ...]`, `components: tuple[VectorArrow, ...]`, `projection_segments: tuple[VectorArrow, ...]`, `right_angle_markers: tuple[tuple[tuple[float, ...], tuple[float, ...], tuple[float, ...]], ...]`.

### Constructed Geometry Types (`GeometryScene`, Part 18)
- `GeometryPoint`: `label: str`, `x: float`, `y: float`.
- `GeometrySegment`: `start_label: str`, `end_label: str`, `p1: tuple[float, float]`, `p2: tuple[float, float]`, `length_label: str | None`, `dashed: bool = False`.
- `GeometryArc`: `center: tuple[float, float]`, `radius: float`, `start_angle_deg: float`, `end_angle_deg: float`, `label: str | None`.
- `GeometryAngleMark`: `vertex_label: str`, `vertex: tuple[float, float]`, `arm1_deg: float`, `arm2_deg: float`, `is_right_angle: bool = False`, `label: str | None`.
- `ConstructionStep`: `step_index: int`, `action: str` (`"place_point"`, `"draw_segment"`, `"draw_arc"`, `"mark_angle"`), `target: str`, `description: str`.
- `GeometryScene`: `shape: str`, `points`, `segments`, `arcs`, `angle_marks`, `construction`.

---

## Reference SVG Exporter (`graph_scene_svg`)

- Coordinate mapping: `sx(x) = (x - x_min)/(x_max - x_min) * width`, `sy(y) = height - (y - y_min)/(y_max - y_min) * height`.
- Regions render as `<polygon fill="gray" fill-opacity="0.2" stroke="none"/>`.
- Solid curves render as `<polyline fill="none" stroke="black"/>`; dashed boundaries (`line_style="dashed"`) add `stroke-dasharray="6,4"`.
- Asymptote annotations render as `<line stroke="gray" stroke-dasharray="4,4"/>`.
- Vector arrows/guides render as `<line/>` (dashed when `dashed=True`) with head markers `<circle r="3" fill="black"/>`.
- `GeometryScene` segments render as `<line/>`, circular arcs as `<polyline/>`, and vertices as `<circle r="3" fill="black"/>`.
- Open markers (`hole`, `open_endpoint`) render with `fill="white"`; closed markers (`closed_endpoint`, `vertex`, `focus`, `center`, `root`, `complex_point`) render with `fill="black"`.
