# Part 17 Report — Vectors & Coordinate Geometry

## Built

- **Deterministic 2D/3D vector derivation module** ([`vectors.py`](../../src/stepsolver/derivation/vectors.py)):
  - Arithmetic & components: `vector_add_steps`, `vector_subtract_steps`, `vector_scale_steps`, `vector_components_steps` ($PQ = Q - P$), and `vector_linear_combination_steps` (solving $c = \sum a_i u_i$ via exact RREF with substitution check and `NoSolutionValue` handling).
  - Norms & products: `vector_magnitude_steps`, `vector_unit_steps`, `vector_dot_steps`, `vector_cross_steps` (3D with $u \cdot (u \times v) = 0$ check), `vector_scalar_triple_steps` ($u \cdot (v \times w)$ with coplanarity note), `vector_angle_steps` (exact radians/degrees via $\arccos$), `vector_projection_steps` (projection $\operatorname{proj}_v(u)$ and rejection $u - \operatorname{proj}_v(u)$ verified orthogonal), `vector_relation_steps` (orthogonality, parallelism with scalar factor, equality), and `vector_direction_cosines_steps` ($\sum \cos^2 \alpha_i = 1$ verified).
  - Vector lines & planes: `vector_line_equations_steps` (parametric, symmetric, 2D Cartesian), `vector_point_line_distance_steps` (with perpendicular foot verified), `vector_line_relation_steps` (`coincident`, `parallel`, `intersecting`, `skew`), `plane_from_points_steps` (3-point cross-product normal and collinear check), and `point_plane_distance_steps`. Zero vectors and dimension mismatches return explained `UnsolvedResult` values with explicit `reason_code`.
- **Coordinate geometry derivation module** ([`coord_geometry.py`](../../src/stepsolver/derivation/coord_geometry.py)):
  - Points & lines: `point_distance_steps`, `midpoint_steps`, `section_formula_steps` (internal/external $m:n$ ratio), `line_slope_steps` (returning `UndefinedResult` on vertical lines), `line_from_points_steps`, `line_from_point_slope_steps`, `convert_line_form_steps` (all standard forms: `slope_intercept`, `point_slope`, `two_point`, `standard`/`general`, `intercept`, `parametric`), `parallel_perpendicular_line_steps`, `line_intersection_steps` (unique, `NoSolutionValue`, `UniversalSolutionValue`), `point_line_distance_2d_steps`, `triangle_area_shoelace_steps`, and `points_collinear_steps`.
  - Circles & conic hooks: `circle_to_general_steps`, `circle_to_center_radius_steps` (completing the square; handles negative $r^2$ via `NoSolutionValue`), `circle_line_intersection_steps` (secant, tangent, disjoint verified), `circle_tangent_steps` (boundary tangent + exterior polar-chord tangents), and `identify_conic_steps` (reusing Part 15 `analyze_conic`).
  - Coordinate systems & point transformations: polar $\leftrightarrow$ Cartesian, cylindrical $\leftrightarrow$ Cartesian, spherical $\leftrightarrow$ Cartesian (exact symbolic expressions in radians/degrees), and 2D `translate_point_steps`, `rotate_point_steps`, `reflect_point_steps` (`x_axis`, `y_axis`, `origin`, `y=x`, `y=-x`, or arbitrary $Ax + By + C = 0$), and `dilate_point_steps`.
- **Drawable vector & coordinate geometry scene data** ([`graph_vectors.py`](../../src/stepsolver/graph_vectors.py), [`graph_model.py`](../../src/stepsolver/graph_model.py), [`graph.py`](../../src/stepsolver/graph.py), [`docs/graph-scene-format.md`](../graph-scene-format.md)):
  - Added `VectorArrow`, `VectorSceneData`, and optional `GraphScene.vector_scene` with deterministic `graph_scene_json` / `graph_scene_from_json` round-tripping and SVG rendering in `graph_scene_svg`.
  - Exposed `graph_vectors`, `graph_vector_projection`, `graph_coordinate_geometry` on `Solver` and package root [`__init__.py`](../../src/stepsolver/__init__.py).
- **Capability matrix**: updated `Geometry / vectors` row to `demonstrated` in [`docs/capability-matrix.md`](../capability-matrix.md).

## Tests added (ids)

- `tests/test_vectors_geometry_part17.py` (8 test functions):
  - `test_vector_arithmetic_components_linear_combinations_and_norms`
  - `test_vector_products_angles_projections_relations_and_cosines`
  - `test_vector_lines_planes_and_3d_relations`
  - `test_vector_property_identities_and_degenerate_cases`
  - `test_coordinate_geometry_points_lines_shoelace_and_collinearity`
  - `test_circles_tangents_conics_conversions_and_transformations`
  - `test_vector_and_geometry_scenes_round_trip_json_and_svg`
  - `test_part17_edge_cases_reflections_3d_scenes_and_errors`

## Measured timings (warm, local VM)

- `vector_cross_3d`: `p50 = 0.16 ms`, `p95 = 0.36 ms`
- `vector_projection_3d`: `p50 = 0.42 ms`, `p95 = 1.31 ms`
- `line_relation_3d_skew`: `p50 = 0.87 ms`, `p95 = 2.00 ms`
- `circle_complete_square`: `p50 = 2.02 ms`, `p95 = 2.93 ms`
- `circle_tangent_ext`: `p50 = 34.30 ms`, `p95 = 36.94 ms`
- `spherical_round_trip`: `p50 = 25.89 ms`, `p95 = 27.81 ms`
- `vector_projection_scene`: `p50 = 0.07 ms`, `p95 = 0.13 ms`

## Verification & quality checks

- `tests/test_vectors_geometry_part17.py` with coverage: **8 passed**, **92.05% branch+line coverage** across `coord_geometry.py` (92%), `vectors.py` (93%), and `graph_vectors.py` (87%).
- `mypy`: 0 errors across `vectors.py`, `coord_geometry.py`, `graph_vectors.py`, `graph_model.py`, `graph.py`, and `tests/test_vectors_geometry_part17.py`.
- `pyright`: 0 errors, 0 warnings across those 6 files.
- `ty`: all checks passed across those 6 files.
- `poetry check --strict` & `git diff --check`: passed.
- Combined regression run (Part 15 + Part 16 + Part 17 + core checks): passed.

## Decisions

- Separated vectors (`vectors.py`), coordinate geometry (`coord_geometry.py`), and drawable scene construction (`graph_vectors.py`) rather than modifying `sympy_backend.py` query parsing, keeping exact SymPy derivations crisp behind typed `Solver` entry points.
- Reused `analyze_conic` from Part 15 inside `identify_conic_steps` (`Solver.identify_conic_with_steps`) rather than duplicating quadratic conic classification logic.
- Used the standard physics spherical convention $(\rho, \theta, \phi)$ where $\theta = \operatorname{atan2}(y, x)$ is azimuth and $\phi = \arccos(z/\rho)$ is polar angle, stated explicitly in both step explanations and docstrings.

## Next-part risks

- No new risks for Part 18+: `VectorSceneData` defaults to `None` on `GraphScene`, preserving backward compatibility for all earlier graph consumers.
