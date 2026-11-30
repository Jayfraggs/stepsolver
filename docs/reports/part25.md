# Part 25 Report — Visual Learning Scenes (Data-Only)

## Built

- **Versioned data-only scene descriptors** ([`scenes.py`](../../src/stepsolver/scenes.py)):
  - `FractionBarScene`: equivalent fractions, common denominators, `+`, `-`, `*` (unit-square area grid), `/`, and fraction-to-decimal on a `NumberLineScene` using relative segment geometry and semantic roles.
  - `AlgebraTilesScene`: `represent`, `factor_rectangle`, and `complete_the_square` (including zero-pair tracking), with `verify_algebra_tiles_consistency` enforced against the symbolic polynomial.
  - `EquationBalanceScene`: balanced (`tilt = 0.0`) step states paired to linear equation derivations, unwrapping `introduced_*`, `crossed_out`, and `grouped` pedagogical AST markers into highlighted `BalanceItem`s.
  - `GraphTransformationScene`, `GeometryConstructionScene`, and `number_line_visual_scene`: reuse Part 15 [`transformation_keyframes`](../../src/stepsolver/graph_params.py), Part 18 [`construct_*_scene`](../../src/stepsolver/graph_geometry.py), and [`NumberLineScene`](../../src/stepsolver/graph_model.py) for comparisons, intervals, and inequalities.
  - `StepAnimation`: derived **1:1 from `SolutionStep`** (`step_number`, `rule`, normalized `t`, and reduced-motion `static_end_state`), returning `None` for unsolved, unsupported, empty, or opaque backend steps.
  - Deterministic `visual_scene_json` (`sort_keys=True`, `allow_nan=False`), `visual_scene_from_json` round-tripper, and reference SVG snapshot exporter `visual_scene_svg`.
- **Opt-in gating & schema docs**:
  - Wired `SolveOptions.include_scenes` into [`Solver.solve`](../../src/stepsolver/solver.py), [`ExactResult.scenes`](../../src/stepsolver/results.py), and [`solve_payload`](../../src/stepsolver/presentation.py) (omitted by default and in `RESULT_ONLY` unless `include_scenes=True` is explicitly set); exported scene APIs in [`__init__.py`](../../src/stepsolver/__init__.py).
  - Documented every scene type and field in [`docs/scene-format.md`](../scene-format.md) and marked `Visual scenes / graph engine` as `demonstrated` in [`docs/capability-matrix.md`](../capability-matrix.md).

## Tests added (ids)

- `tests/test_visual_scenes_part25.py` (6 test functions):
  - `test_fraction_bar_scene_exactness_and_roundtrip`
  - `test_algebra_tiles_symbolic_consistency_and_modes`
  - `test_equation_balance_graph_transformation_geometry_and_number_line`
  - `test_step_animation_1_to_1_integrity_and_unsupported_guard`
  - `test_include_scenes_gating_and_no_color_or_pixel_fields`
  - `test_scenes_edge_and_error_branches`

## Measured timings (warm, local VM, mean of 3 calls)

- `fraction_bar(multiply)`: `0.12 ms`
- `algebra_tiles(factor_rectangle)`: `1.03 ms`
- `graph_transformation(5 frames)`: `2.79 ms`
- `solve(linear, include_scenes=True)`: `12.77 ms`

## Verification & quality checks

- `tests/test_visual_scenes_part25.py` with coverage: **6 passed**, **90.70% branch+line coverage** (`scenes.py`).
- `mypy` (`scenes.py`), `pyright` (`scenes.py`, `test_visual_scenes_part25.py`), and `ty check` (`scenes.py`, `test_visual_scenes_part25.py`): **0 errors / 0 warnings**.
- Combined regression suite across Part 25, graph engine/advanced, Part 18 geometry, Part 24 LP, public API, isolated mode, and engine-only split (`69 passed`), `poetry check --strict`, and `git diff --check`: passed. (Note: `tests/test_result_serialization.py::test_math_value_union_matches_value_registry` has a pre-existing Part 07 failure on `ComplexNumber`/`PolarComplexNumber`/`ComplexRootsValue` unrelated to Part 25.)
