# Part 18 Report — Geometry from Typed Givens

## Built

- **Formula registry & plane/solid geometry engine** ([`geometry_formulas.py`](../../src/stepsolver/derivation/geometry_formulas.py), [`docs/geometry-formulas.md`](../geometry-formulas.md)):
  - Registered 28 named `GeometryFormula` entries covering triangles, polygons, circles, and 3D solids (`GEOMETRY_FORMULAS`, `list_geometry_formulas`, `get_geometry_formula`), each producing explicit **Formula → Substitution → Evaluation** steps with exact $\pi$/radical results, decimal approximations, and verification records.
  - **Unit awareness via Part 05**: `_normalize_lengths` converts heterogeneous length inputs (scalars, `(val, unit)` tuples, or `'50 cm'` strings across `m`, `km`, `cm`, `mm`, `in`, `ft`, `yd`, `mi`) into unified length/area/volume units and rejects incompatible dimensions (`reason_code="incompatible_unit"`) or non-positive lengths (`reason_code="non_positive_dimension"`).
  - **Shape classification (`classify_shape_steps`)**: classifies triangles (`equilateral`, `isosceles`, `scalene` × `acute`, `right`, `obtuse`) validating triangle inequality and angle sum $= 180^\circ$, plus ordered 2D quadrilaterals (`square`, `rectangle`, `rhombus`, `parallelogram`, `isosceles_trapezoid`, `trapezoid`, `kite`, `general_quadrilateral`) with explicit geometric reasons.
  - **Plane figures & circles (`plane_figure_steps`, `circle_measures_steps`)**: triangle areas (Heron, SAS, base-height, equilateral), rectangle, square, parallelogram, rhombus/kite, trapezoid, regular $n$-gon, arbitrary polygon (reusing Part 17 shoelace + perimeter), and circle circumference, area, arc length, sector area, chord length, and segment area.
  - **Right, special & similar triangles (`right_triangle_steps`, `special_triangle_steps`, `similar_triangles_steps`)**: Pythagoras solving with verification, `30-60-90` and `45-45-90` ratios, and SSS similarity / scale factors ($k$, $k^2$, $k^3$), alongside Part 12 `solve_triangle` / `solve_ssa`.
  - **Solids & composites (`solid_geometry_steps`, `composite_solid_steps`)**: `cube`, `rectangular_prism`, general `prism`, `cylinder`, `cone`, `pyramid`, `sphere`, `hemisphere`, and additive/subtractive composite volumes.
  - **Unknown solving & proof boundary (`solve_geometry_unknown_steps`, `geometry_proof_unsupported`)**: builds algebraic equations from any registered formula, solves via Part 10 `Solver.solve`, rejects complex/non-positive roots, and verifies solutions by substitution; proof queries return `UnsolvedResult(reason_code="unsupported")`.
- **Deterministic diagram construction (`GeometryScene`)** ([`graph_geometry.py`](../../src/stepsolver/graph_geometry.py), [`graph_model.py`](../../src/stepsolver/graph_model.py), [`graph.py`](../../src/stepsolver/graph.py), [`docs/graph-scene-format.md`](../graph-scene-format.md)):
  - Added `GeometryPoint`, `GeometrySegment`, `GeometryArc`, `GeometryAngleMark`, `ConstructionStep`, and `GraphScene.geometry_scene` with deterministic Law-of-Cosines SSS triangle placement, rectangle/circle/regular-polygon construction, right-angle marks, animation-ready `ConstructionStep` sequence, SVG rendering, and JSON round-tripping.
- **Public API & Documentation**: exposed all Part 18 methods and scene constructors on [`Solver`](../../src/stepsolver/solver.py) and [`__init__.py`](../../src/stepsolver/__init__.py); updated [`docs/capability-matrix.md`](../capability-matrix.md), [`docs/geometry-formulas.md`](../geometry-formulas.md), and [`docs/graph-scene-format.md`](../graph-scene-format.md).

## Tests added (ids)

- `tests/test_geometry_typed_part18.py` (6 test functions):
  - `test_formula_registry_and_shape_classification`
  - `test_plane_figures_circles_and_unit_awareness`
  - `test_right_special_similar_and_part12_triangles`
  - `test_solids_composite_unknown_solving_and_proof_boundary`
  - `test_geometry_scene_construction_consistency_and_round_trip`
  - `test_part18_invalid_givens_negatives_and_edge_cases`

## Measured timings (warm, local VM)

- `classify_quadrilateral`: `p50 = 0.29 ms`, `p95 = 0.38 ms`
- `heron_area`: `p50 = 1.86 ms`, `p95 = 1.89 ms`
- `circle_sector_all`: `p50 = 49.54 ms`, `p95 = 50.68 ms`
- `cone_volume_sa`: `p50 = 20.52 ms`, `p95 = 23.87 ms`
- `composite_silo`: `p50 = 39.92 ms`, `p95 = 42.01 ms`
- `solve_unknown_radius`: `p50 = 27.58 ms`, `p95 = 57.59 ms`
- `construct_triangle_sss`: `p50 = 0.08 ms`, `p95 = 0.12 ms`

## Verification & quality checks

- `tests/test_geometry_typed_part18.py` with coverage: **6 passed**, **93.13% branch+line coverage** (`geometry_formulas.py` 93%, `graph_geometry.py` 96%).
- `mypy`, `pyright`, and `ty`: 0 errors and 0 warnings across `geometry_formulas.py`, `graph_geometry.py`, `graph_model.py`, `graph.py`, and `tests/test_geometry_typed_part18.py`.
- Regression suite (Parts 05, 12, 15, 16, 17, 18 + core checks), `poetry check --strict`, and `git diff --check`: passed.

## Decisions

- Filtered non-real/complex roots in `solve_geometry_unknown_steps` alongside non-positive roots so negative area/volume targets (e.g., `s^2 = -4`) return `UnsolvedResult(reason_code="no_positive_solution")` instead of an imaginary root `2*i`.
- Preserved Part 05 unit factors cleanly inside `_LENGTH_FACTORS` while supporting heterogeneous length inputs (`(value, unit)` and `'50 cm'` strings) normalized to either the first explicit length unit or a user-specified `unit`.

## Next-part risks

- Part 25 (Visual learning scenes) can animate `GeometryScene.construction` directly using `step_index`, `action`, and `target`.
