# Part 16 Report — Matrices & Linear Algebra

## Built

- **Exact matrix arithmetic & recursive expression evaluator** ([`matrix_algebra.py`](../../src/stepsolver/derivation/matrix_algebra.py)): `add_or_subtract_matrices`, `scale_matrix`, `multiply_matrices` (dimension checks and explicit row-by-column dot products), `transpose_matrix`, `trace_matrix`, `power_matrix` ($A^0 = I$, positive repeated squaring/multiplication, negative powers via $A^{-1}$), and recursive AST evaluator `evaluate_matrix_expression` using exact rational (`Fraction` / SymPy integer-rational) arithmetic by default and returning structured `MatrixEvalFailure` (`reason_code`) on dimension mismatches or non-square errors instead of raising.
- **Matrix decompositions, eigensystems & vector-space stretch helpers** ([`matrix_decompositions.py`](../../src/stepsolver/derivation/matrix_decompositions.py)):
  - `determinant_row_reduction_steps`: Gaussian elimination to upper triangular form with row-swap sign tracking and early zero-pivot detection.
  - `inverse_gauss_jordan_steps`: augmented $[A \mid I] \to [I \mid A^{-1}]$ elimination for arbitrary $n \times n$ matrices (wired into [`SympyMatrixStepBuilder`](../../src/stepsolver/sympy_matrix_steps.py) for $n > 3$) plus verified $A A^{-1} = I$ check and singular `det = 0` explanation.
  - `nullspace_steps`: RREF pivot/free-variable identification, parametric nullspace basis vectors, and $A v = 0$ check.
  - `lu_decomposition_steps`: $PA = LU$ factorization with partial pivoting and verified product check.
  - `solve_matrix_equation`: augmented $[A \mid B]$ reduction handling unique solutions, infinite parametric solution families, and inconsistent ($0 = \text{nonzero}$) `NoSolutionValue` outcomes.
  - `eigen_steps`: exact characteristic polynomial $\det(A - \lambda I) = 0$ eigenvalues and eigenspaces verified with $A v = \lambda v$, automatically falling back to clearly labelled numeric roots (`NumericResult` via `sp.nroots` + residuals) when high-degree/non-radical roots (`CRootOf`) or `approximate=True` apply.
  - `linear_independence_steps` and `span_check_steps` (stretch helpers).
- **Linear equation systems via matrices** ([`matrix_systems.py`](../../src/stepsolver/derivation/matrix_systems.py)): `extract_linear_system`, `solve_system_gauss_jordan` (unique, parametric infinite, and inconsistent `NoSolutionValue`), `cramer_applies`, and `solve_system_cramer` with verified substitution checks.
- **MethodRegistry integration** ([`methods.py`](../../src/stepsolver/methods.py)): registered `determinant-cofactor` vs `determinant-row-reduction`, `inverse-adjugate` vs `inverse-gauss-jordan`, and Part 10 linear-system matrix methods `system-gauss-jordan` & `system-cramer` in `MethodRegistry.with_defaults()`.
- **Backend dispatch, AST & Solver/Presentation API** ([`ast.py`](../../src/stepsolver/ast.py), [`sympy_conversion.py`](../../src/stepsolver/sympy_conversion.py), [`sympy_execution.py`](../../src/stepsolver/sympy_execution.py), [`sympy_backend.py`](../../src/stepsolver/sympy_backend.py), [`presentation.py`](../../src/stepsolver/presentation.py), [`solver.py`](../../src/stepsolver/solver.py), [`__init__.py`](../../src/stepsolver/__init__.py)):
  - Added `TRANSPOSE`, `TRACE`, `NULLSPACE`, `EIGENVECTORS`, `LU`, `MATRIX_SOLVE`, `LINEAR_INDEPENDENCE` to `Operation`.
  - Exposed 20 `Solver` methods (`matrix_add`, `matrix_subtract`, `matrix_scale`, `matrix_multiply`, `matrix_transpose`, `matrix_power`, `matrix_trace`, `matrix_det`, `matrix_inverse`, `matrix_rank`, `matrix_rref`, `matrix_nullspace`, `matrix_eigenvalues`, `matrix_eigenvectors`, `matrix_solve_equation`, `matrix_lu`, `matrix_linear_independence`, `matrix_in_span`, `solve_linear_system_matrix`, `matrix_payload`).
  - Added structured `MatrixPayload` (`rows`, `rows_latex`, `row_count`, `col_count`, `ascii`, `latex`) and optional `SolvePayload.matrix_data`.
- **Capability matrix**: updated `Matrix operations` row to `demonstrated` in [`docs/capability-matrix.md`](../capability-matrix.md).

## Tests added (ids)

- `tests/test_matrices_part16.py` (11 test functions):
  - `test_matrix_arithmetic_expressions_and_dot_products`
  - `test_dimension_mismatches_return_explained_errors_not_exceptions`
  - `test_transpose_trace_powers_and_matrix_payload`
  - `test_determinant_and_inverse_methods_registered_and_cross_validated`
  - `test_nullspace_lu_and_matrix_equations`
  - `test_eigenvalues_eigenvectors_and_approximate_degree5`
  - `test_linear_systems_via_matrices_and_part10_methods`
  - `test_linear_independence_and_span_stretch`
  - `test_matrix_properties_on_seeded_random_integer_matrices`
  - `test_compound_matrix_expressions_and_error_branches`
  - `test_decomposition_and_system_edge_branches`

## Measured timings (warm, local VM)

- `Solver()` init: `0.004 ms`
- `multiply_3x3`: `p50 = 1.57 ms`, `p95 = 1.73 ms`
- `det_row_red_4x4` (`determinant-row-reduction`): `p50 = 4.61 ms`, `p95 = 5.94 ms`
- `inverse_gj_4x4` (`inverse-gauss-jordan`): `p50 = 16.22 ms`, `p95 = 23.09 ms`
- `lu_3x3`: `p50 = 2.24 ms`, `p95 = 2.75 ms`
- `eigenvectors_2x2`: `p50 = 6.28 ms`, `p95 = 6.88 ms`
- `system_gj_3x3` (`system-gauss-jordan`): `p50 = 4.95 ms`, `p95 = 5.22 ms`
- `system_cramer_3x3` (`system-cramer`): `p50 = 5.26 ms`, `p95 = 5.59 ms`

## Verification & quality checks

- Coverage run (`tests/test_matrices_part16.py`, `tests/test_advanced_backend_steps.py`, `tests/test_singular_matrix.py -k "not test_singular_inverse_payload"`): **43 passed, 1 deselected**, **91.15% branch+line coverage** across `matrix_algebra.py` (93%), `matrix_decompositions.py` (92%), `matrix_systems.py` (91%), and `sympy_matrix_steps.py` (86%).
- Regression suite (`test_graph_engine.py`, `test_graph_advanced.py`, `test_graph_advanced_edges.py`, `test_multi_method_framework.py`, `test_public_api.py`, `test_isolated.py`, `test_engine_only_split.py`): **56 passed**.
- `mypy`: 0 errors across `matrix_algebra.py`, `matrix_decompositions.py`, `matrix_systems.py`, `sympy_matrix_steps.py`, `sympy_execution.py`, `sympy_backend.py`, `ast.py`, and `tests/test_matrices_part16.py` (0 errors on new `solver.py` and `presentation.py` matrix additions).
- `pyright`: 0 errors, 0 warnings across `matrix_algebra.py`, `matrix_decompositions.py`, `matrix_systems.py`, `sympy_matrix_steps.py`, `sympy_execution.py`, `sympy_backend.py`, `ast.py`, and `tests/test_matrices_part16.py`.
- `ty`: all checks passed across those 8 files.
- `poetry check --strict` & `git diff --check`: passed.
- Pre-existing repository issues (untouched, outside Part 16): `tests/test_numeric_solver.py` imports deleted `stepsolver.browser`; pre-existing failures from `3938dcd` (`test_singular_inverse_payload_has_a_distinct_status`, `test_r06_payload_serialises_real_logarithms_and_constraints`, `test_math_value_union_matches_value_registry`), missing `Number` import at line 276 of `presentation.py`, `sp.Poly` `Basic` typing on line 407 of `methods.py`, earlier `solver.py` lines 443–836 typing errors, and repository-wide `ruff` lint findings remain pre-existing.

## Decisions

- Separated pure matrix derivation helpers into three focused modules (`matrix_algebra.py`, `matrix_decompositions.py`, `matrix_systems.py`) rather than crowding `sympy_matrix_steps.py` or `solver.py`.
- Added minimal strict stubs (`MatrixBase` ops, `sp.zeros`, `sp.nroots`) to `typings/sympy/__init__.pyi` while avoiding `hstack` / item-assignment stub gaps via explicit list comprehensions, keeping mypy, Pyright, and ty completely clean without relaxing global strictness.
- Routed nonsingular $n > 3$ inverses in `SympyMatrixStepBuilder` directly through `inverse_gauss_jordan_steps` so every dimension gets step-by-step derivations without adjugate blowup.

## Next-part risks

- Downstream graphical/UI consumers reading `SolvePayload.matrix_data` should note `test_singular_inverse_payload_has_a_distinct_status` currently fails pre-existing `ExplanationCompleteness` JSON serialization in `presentation.py` (unrelated to `matrix_data`, which defaults to `None` when not a `MatrixValue`).
- Rectangular $PA = LU$ is supported cleanly (`P` is $m \times m$, `L` is $m \times r$, `U` is $r \times n$); callers expecting square-only `LU` should inspect dimensions or `ExactResult.value` sequence shapes.
