# Part 21 Report — Calculus II: Integrals and Area

## Built

- **Integrals, improper limits & area engine** ([`integrals.py`](../../src/stepsolver/derivation/integrals.py)):
  - **Deterministic technique-selection order (`INTEGRATION_TECHNIQUE_ORDER`)**:
    1. `elementary` (power, constants, sums, exp, trig, `1/x`, inverse-trig)
    2. `u_substitution`
    3. `trigonometric_integral`
    4. `trig_substitution`
    5. `completing_the_square`
    6. `partial_fractions` (Part 09 / `sp.apart`)
    7. `integration_by_parts` (LIATE, tabular, cyclic)
    8. `rational_radical`
  - **`indefinite_integral_steps`**: selects or honors a requested integration technique (reusing `derive_indefinite_integral` where applicable), states `+ C`, verifies symbolically ($dF/dx - f(x) = 0$) + numerically (central difference quotients), and refuses to fabricate steps for non-elementary integrals (`UnsolvedResult(reason_code="unsupported")` by default, or `ExactResult` with `steps=()` / `answer_only` completeness when `allow_special=True` returns a named special function such as `erf`).
  - **`definite_integral_steps`**: evaluates proper definite integrals via even/odd symmetry on `[-a, a]` and Fundamental Theorem of Calculus, detects infinite bounds and endpoint/interior singularities for improper limit-based convergence/divergence (`ExactResult` vs `DivergentResult`), and cross-checks finite results with adaptive `mpmath.quad` quadrature.
  - **Applications & Part 15 shading**:
    - `area_between_curves_steps`: solves $f(x) - g(x) = 0$ on $(a, b)$, splits $[a, b]$ at real crossings, integrates $|f - g|$ positively per sub-region, and cross-checks with `mpmath.quad`.
    - `build_area_shading_scene`: generates sampled closed `GraphRegion` / `GraphScene` polygons and boundaries compatible with Part 15 visual scenes.
    - `average_value_steps`, `arc_length_steps`, and `volume_of_revolution_steps` (`disk_washer` and `shell`).
- **Public API & Documentation**: exposed `integrate_indefinite`, `integrate_definite`, `area_between_curves`, `area_shading_scene`, `average_value`, `arc_length`, and `volume_of_revolution` on [`Solver`](../../src/stepsolver/solver.py); updated [`docs/capability-matrix.md`](../capability-matrix.md) (`Integral families` $\rightarrow$ `demonstrated`).

## Tests added (ids)

- `tests/test_integrals_part21.py` (5 test functions):
  - `test_seeded_indefinite_techniques_and_verification`
  - `test_non_elementary_integrals_honesty`
  - `test_definite_symmetry_improper_classification_and_mpmath_check`
  - `test_area_between_curves_crossings_shading_average_arc_and_volume`
  - `test_part21_edge_and_error_branches`

## Measured timings (warm, local VM, mean of 3 calls)

- `integrate_indefinite(u_sub: 2*x*exp(x^2))`: `74.64 ms`
- `integrate_indefinite(IBP: x*exp(x))`: `169.32 ms`
- `integrate_indefinite(partial_frac: (2x+3)/(x^2-1))`: `893.47 ms`
- `integrate_definite(x^2, -2..2)`: `17.98 ms`
- `integrate_definite(improper: 1/x^2, 1..oo)`: `71.93 ms`
- `area_between_curves(sin(x), 0, 0..2*pi)`: `389.16 ms`
- `area_shading_scene(x^2, x, 0..2)`: `9.19 ms`
- `volume_of_revolution(disk: x, 0..2)`: `39.74 ms`

## Verification & quality checks

- `tests/test_integrals_part21.py` with coverage: **5 passed**, **90.40% branch+line coverage** (`integrals.py`).
- Combined regression suite (`test_integrals_part21.py`, `test_calculus_part20.py`, `test_sequences_series_part19.py`, `test_real_log_antiderivatives.py`, `test_derivation.py`, `test_lhopital_pedagogy.py`, `test_graph_engine.py`, `test_graph_advanced.py`, `test_public_api.py`, `test_isolated.py`, `test_engine_only_split.py`, excluding pre-existing `test_r06_payload_serialises_real_logarithms_and_constraints`): **83 passed, 1 deselected**.
- `mypy`, `pyright`, `ty check` (`integrals.py`, `test_integrals_part21.py`), `poetry check --strict`, and `git diff --check`: passed with 0 errors.
