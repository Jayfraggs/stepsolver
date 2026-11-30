# Part 24 Report — Linear Programming

## Built

- **Typed LP input & scope guard** ([`linear_programming.py`](../../src/stepsolver/derivation/linear_programming.py)):
  - `LinearConstraint`, `LinearProgramSpec`, and `normalize_lp_spec` coerce coefficient sequences or expression/relation inputs (`<=`, `>=`, `=`, `max`/`min`, per-variable `non_negative` flags, `objective_offset`) into exact `Fraction` form.
  - `integer=True` returns `UnsolvedResult(reason_code="unsupported")` with rule `lp.integer_unsupported`.
- **2-variable graphical method & feasible-region scene**:
  - `lp_graphical_steps` converts constraints and non-negativity bounds into Part 15 [`LinearHalfPlane`](../../src/stepsolver/graph_regions.py) objects, computes exact rational pairwise vertices, checks parallel-slab boundaries and recession rays, flags degenerate vertices (`>= 3` active distinct boundary lines), evaluates the objective at every extreme point, and reports multiple optima (optimal edge endpoints or optimal ray).
  - `lp_feasible_scene` / [`Solver.graph_feasible_region`](../../src/stepsolver/solver.py) builds a Part 15 `GraphScene(scene_kind="region")` auto-fitted around extreme points with exact `GraphRegion.exact_vertices`, `vertex` + optimal `extremum` markers, and `z*` annotation, documented in [`docs/graph-scene-format.md`](../graph-scene-format.md).
- **Two-phase Bland's rule simplex & Part 08 registration**:
  - `lp_simplex_steps` handles free variables ($x = x^+ - x^-$), normalizes negative RHS rows, introduces slack/surplus/artificial columns, executes exact `Fraction` Phase 1 and Phase 2 pivots using Bland's rule (preventing cycling on degenerate steps), drops redundant zero-valued artificial equality rows, explores zero-reduced-cost alternative optimal bases, and exposes `lp-graphical` and `lp-simplex` in [`MethodRegistry.with_defaults`](../../src/stepsolver/methods.py).

## Tests added (ids)

- `tests/test_linear_programming_part24.py` (13 test functions):
  - `test_textbook_2d_lp_graphical_and_simplex_agree`
  - `test_minimization_two_phase_simplex_ge_and_eq_and_negative_rhs`
  - `test_3d_lp_with_equality_and_redundant_row_and_graphical_guard`
  - `test_free_variable_and_zero_constraints_cases`
  - `test_infeasible_lp_honest_outcome_and_empty_scene`
  - `test_unbounded_lp_and_unbounded_feasible_with_finite_optimum`
  - `test_multiple_optima_optimal_edge_and_optimal_ray`
  - `test_degenerate_vertices_and_blands_rule_termination`
  - `test_integer_programming_returns_unsupported`
  - `test_random_2d_feasible_problems_against_oracle_and_simplex`
  - `test_part08_method_registry_registration_and_cross_validation`
  - `test_lp_feasible_scene_serialization_and_svg`
  - `test_lp_auto_dispatch_parallel_slab_and_validation_errors`

## Measured timings (warm, local VM, mean of 3 calls)

- `lp_graphical(2D)`: `3.12 ms`
- `lp_simplex(2D)`: `2.61 ms`
- `lp_simplex(3D, two-phase)`: `0.86 ms`
- `graph_feasible_region(2D)`: `3.41 ms`

## Verification & quality checks

- `tests/test_linear_programming_part24.py` with coverage: **13 passed**, **90.65% branch+line coverage** (`linear_programming.py`).
- `mypy` (`linear_programming.py`), `pyright` (`linear_programming.py`, `test_linear_programming_part24.py`), and `ty check` (`linear_programming.py`, `test_linear_programming_part24.py`): **0 errors / 0 warnings**.
- Combined regression suite across Part 24, Part 15/16/08, public API, isolated mode, and engine-only split (`75 passed`), `poetry check --strict`, and `git diff --check`: passed.
