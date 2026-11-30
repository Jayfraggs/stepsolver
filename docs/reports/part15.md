# Part 15 Report — Graph Engine Advanced

## Built

- **Whitelisted pure-Python multi-variable AST evaluator** ([`graph_eval.py`](../../src/stepsolver/graph_eval.py)): `CompiledExpression` and `compile_graph_expression` supporting arbitrary bound variables/parameters, rational/fractional powers (odd roots of negative bases), binary functions (`atan2`, `min`, `max`, `log`), factorials, and complex-plane evaluation without `eval`/`exec`.
- **Extended versioned scene model** ([`graph_model.py`](../../src/stepsolver/graph_model.py), [`graph.py`](../../src/stepsolver/graph.py)): added `RegionMask`, `GraphRegion`, `NumberLineInterval`, `NumberLineScene`, `DirectionFieldVector`, `DirectionField`, `ConicInfo`, `SurfaceGrid`, `QuadricInfo`, `GraphSeries.line_style`/`kind`/`parameter_range`, deterministic JSON (`allow_nan=False`) round-tripping, and reference SVG rendering for polygons, dashed boundaries, asymptotes, and open/closed endpoint markers.
- **Implicit 2D relations** ([`graph_implicit.py`](../../src/stepsolver/graph_implicit.py)): adaptive marching squares (`sample_implicit`, `graph_implicit`) with center-value saddle disambiguation, pole-jump rejection, 28-step bisection edge refinement, and canonical edge-key polyline stitching (G-12).
- **1D number lines, exact half-plane clipping & 2D inequality regions** ([`graph_regions.py`](../../src/stepsolver/graph_regions.py)):
  - 1-variable inequalities & systems mapped to exact `NumberLineScene` intervals and open/closed markers (G-10).
  - Exact `Fraction` Sutherland–Hodgman half-plane clipping (`LinearHalfPlane`, `clip_half_planes`) with exact polyhedron vertices, boundedness detection, and empty/strict-infeasible handling for Part 24.
  - General nonlinear 2D inequality systems with solid (`<=`/`>=`) vs dashed (`<`/`>`) boundary curves, boolean `RegionMask`, marching-cell polygons, and `point_in_region` membership helper.
- **Piecewise, adaptive parametric/polar curves & ODE direction fields** ([`graph_curves.py`](../../src/stepsolver/graph_curves.py)): `graph_piecewise` with `PiecewiseBranch` and open/closed endpoint markers; cusp/loop-safe adaptive recursive `graph_parametric` and `graph_polar` with explicit `parameter_range`; `graph_direction_field` for `dy/dx = f(x, y)` (Part 22).
- **Conic identification & analytic plotting** ([`graph_conics.py`](../../src/stepsolver/graph_conics.py)): `analyze_conic` and `graph_conic` covering discriminant `B^2 - 4AC`, rotation `theta`, canonical standard form, center, vertices, foci, eccentricity, dashed asymptotes, and degenerate cases.
- **Parameter sliders, scene pairs & transformation keyframes** ([`graph_params.py`](../../src/stepsolver/graph_params.py)): `ParameterSpec`, `ParameterSet`, `CompiledParametricGraph` (single-compile AST reuse + quadratic vertex tracking for G-13), `ScenePair`, `GraphKeyframe`, `parametric_scene_pair`, `parametric_keyframes`, and `transformation_keyframes` (Part 25).
- **Stretch helpers** ([`graph_stretch.py`](../../src/stepsolver/graph_stretch.py)): `sample_surface_grid`, `classify_quadric` (pure-Python 3×3 Jacobi eigenvalues + Gaussian elimination), and `graph_complex_plane`.
- **Public API & Documentation**: exposed on `Solver` ([`solver.py`](../../src/stepsolver/solver.py)) and [`__init__.py`](../../src/stepsolver/__init__.py); documented every scene type and field in [`docs/graph-scene-format.md`](../graph-scene-format.md), updated [`docs/graph-engine.md`](../graph-engine.md) and [`docs/capability-matrix.md`](../capability-matrix.md).

## Tests added (ids)

- `tests/test_graph_advanced.py`:
  - `test_g10_one_variable_inequalities_on_number_line`
  - `test_g12_implicit_circle_and_hyperbola`
  - `test_implicit_pole_does_not_create_spurious_asymptote_segment`
  - `test_exact_half_plane_clipping_and_lp_vertices`
  - `test_region_boundary_styles_and_membership_sampling`
  - `test_piecewise_functions_per_interval_and_endpoints`
  - `test_parametric_and_polar_curves_cusps_loops_and_ranges`
  - `test_conic_identification_table` (11 parametrized cases)
  - `test_g13_parameter_sliders_vertex_tracking_and_latency`
  - `test_direction_field_and_real_fractional_power_eval`
  - `test_stretch_surface_quadric_and_complex_plane`
  - `test_all_advanced_scenes_round_trip_json_and_deterministic_svg`
- `tests/test_graph_advanced_edges.py`:
  - `test_graph_eval_extended_functions_and_errors`
  - `test_conic_coefficients_degenerate_and_validation`
  - `test_curves_piecewise_parametric_polar_and_ode_edges`
  - `test_regions_and_number_line_edge_cases`
  - `test_parameter_set_keyframes_and_validation`
  - `test_stretch_cylinders_cone_surface_and_json_round_trip`

## Measured timings (warm, local VM)

- `Solver()` init: `0.02 ms`
- `implicit_circle` (`x^2 + y^2 = 9`): `p50 = 124.18 ms`, `p95 = 136.94 ms` (< 300 ms budget)
- `linear_clip_4` (4 exact `Fraction` half-planes): `p50 = 3.02 ms`, `p95 = 3.14 ms`
- `nonlinear_region` (`x^2 + y^2 < 9` and `y >= x`): `p50 = 168.56 ms`, `p95 = 216.12 ms` (< 300 ms budget)
- `conic_hyperbola` (`x^2/4 - y^2/9 = 1`): `p50 = 1.76 ms`, `p95 = 1.83 ms`
- `parametric_astroid` (`(cos(t)^3, sin(t)^3)`): `p50 = 5.57 ms`, `p95 = 8.92 ms`
- `polar_rose` (`cos(2*theta)`): `p50 = 2.92 ms`, `p95 = 4.81 ms`
- `direction_field_15x15` (`x - y`): `p50 = 1.24 ms`, `p95 = 3.41 ms`
- `slider_recompute` (`y = (x - a)^2 + b`, 50 moves): `p50 = 1.02 ms`, `p95 = 3.08 ms` (< 100 ms budget)

## Verification & quality checks

- `tests/test_graph_engine.py`, `tests/test_graph_advanced.py`, `tests/test_graph_advanced_edges.py`: **33 passed**, **90.97% branch+line coverage** across all 9 `graph*.py` modules.
- `mypy`: 0 errors across all `src/stepsolver/graph*.py` and both new test modules.
- `pyright`: 0 errors, 0 warnings across all `src/stepsolver/graph*.py` and both new test modules.
- `ty`: all checks passed across all `src/stepsolver/graph*.py` and both new test modules.
- `poetry check --strict` & `git diff --check`: passed.
- Pre-existing repository issues (untouched, outside Part 15): `tests/test_numeric_solver.py` imports deleted `stepsolver.browser`; 3 pre-existing serialization/enum tests (`test_r06_payload_serialises_real_logarithms_and_constraints`, `test_math_value_union_matches_value_registry`, `test_singular_inverse_payload_has_a_distinct_status`) and pre-existing `ruff` findings in earlier V2 files remain from prior commit `3938dcd`.

## Decisions

- Kept scene dataclasses in `graph_model.py` and re-exported them from `graph.py` so Part 14 imports remain intact while avoiding circular imports.
- Updated `poetry.lock` via `poetry lock` so `poetry check --strict` and `poetry install` succeed after the prior commit removed web optional dependencies from `pyproject.toml`.
- Added pure-Python 3×3 Jacobi eigenvalue and Gaussian elimination helpers in `graph_stretch.py` so quadric classification runs without NumPy.

## Next-part risks

- Part 22 (ODEs) can consume `graph_direction_field` directly and should verify `slope is None` rendering on vertical isoclines.
- Part 24 (Linear programming) can consume `clip_half_planes` / `LinearHalfPlane` directly; note that if a 2D LP has unbounded rays, `clipped_vertices` reflects viewport clipping while `true_vertices` holds intersection vertices and `is_bounded` flags unboundedness.
- Part 25 (Visual learning scenes) can consume `ScenePair` and `GraphKeyframe` directly.
