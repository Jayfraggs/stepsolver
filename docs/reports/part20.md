# Part 20 Report — Calculus I: Derivatives, Limits, Tangents

## Built

- **Elementary differentiation extensions** ([`derivatives.py`](../../src/stepsolver/derivation/derivatives.py), [`sympy_conversion.py`](../../src/stepsolver/sympy_conversion.py)):
  - Added remaining trigonometric (`sec`, `csc`, `cot`), inverse trig (`asec`, `acsc`, `acot`), and hyperbolic/inverse hyperbolic (`sech`, `csch`, `coth`, `acosh`, `atanh`, `acoth`, `asech`, `acsch`) chain derivatives plus general exponential base rule $d/dx(a^u) = a^u \ln(a) u'$ directly inside `_derive_function_chain` and `_derive_power_chain`.
- **Calculus I methods & limit engine** ([`calculus.py`](../../src/stepsolver/derivation/calculus.py)):
  - **`differentiate_steps`**: selectable `method="rules"` (reuses `Solver.solve` + central difference-quotient numeric check), `method="limit_definition"` ($\frac{f(x+h)-f(x)}{h}$ $\to$ cancel $\to \lim_{h\to 0}$), and `method="logarithmic"` ($\ln y \to y'/y \to y'$), plus higher-order derivatives (`order >= 1`).
  - **`implicit_differentiation_steps`**: differentiates $F(x,y) = G(x,y)$ or $F(x,y)=0$, isolates $dy/dx = -F_x / F_y$ with total-derivative verification and optional point slope evaluation (`reason_code="undefined"` on vertical tangents).
  - **`tangent_normal_lines_steps`**: computes tangency point $(x_0, y_0)$, slope $f'(x_0)$ with two-sided differentiability check, tangent & normal lines (vertical normal when $m=0$), and links Part 13 `FunctionAnalysis` `analysis_ref`.
  - **`critical_points_steps`**: solves $f'(x) = 0$ and domain singular points where denominator of $f'(x)$ vanishes; classifies `local_minimum`, `local_maximum`, `inflection_or_flat`, and `singular_critical`.
  - **`calculus_limit_steps`**: handles direct substitution, factoring/conjugate, squeeze, infinite dominant terms, all 7 L'Hôpital indeterminate forms (`0/0`, `oo/oo`, `0*oo`, `oo-oo`, `1^oo`, `0^0`, `oo^0`), precondition negative checks (`reason_code="precondition_failed"`), one-sided/infinite (`DivergentResult`) and non-existent (`reason_code="undefined"`) outcomes, and 30-digit Richardson extrapolation sanity checks (`not proof`).
  - **`continuity_check_steps`**: checks $f(a)$, left/right limits, and $\lim_{x\to a} f(x) = f(a)$; classifies `continuous`, `removable_discontinuity`, `infinite_discontinuity`, and `jump` (`undefined`).
- **Public API & Documentation**: exposed `differentiate`, `implicit_differentiate`, `tangent_and_normal`, `critical_points`, `calculus_limit`, and `check_continuity` on [`Solver`](../../src/stepsolver/solver.py); updated [`docs/capability-matrix.md`](../capability-matrix.md).

## Tests added (ids)

- `tests/test_calculus_part20.py` (5 test functions):
  - `test_seeded_derivatives_rules_trig_hyperbolic_any_base_and_higher_order`
  - `test_limit_definition_logarithmic_and_implicit_differentiation`
  - `test_tangent_normal_lines_and_critical_points`
  - `test_limits_all_indeterminate_forms_preconditions_squeeze_and_continuity`
  - `test_part20_edge_and_error_branches`

## Measured timings (warm, local VM, mean of 5 calls)

- `differentiate(rules: sec(2*x))`: `54.70 ms`
- `differentiate(limit_definition)`: `33.07 ms`
- `differentiate(logarithmic: x^x)`: `44.22 ms`
- `implicit_differentiate(x^2+y^2=25)`: `12.63 ms`
- `tangent_and_normal(x^3-3*x, 2)`: `56.41 ms`
- `critical_points(x^3-3*x)`: `24.69 ms`
- `calculus_limit(lhopital: (exp(3*x)-1)/x)`: `21.16 ms`
- `calculus_limit(1^oo: (1+x)^(1/x))`: `31.19 ms`
- `check_continuity((x^2-1)/(x-1), 1)`: `5.94 ms`

## Verification & quality checks

- `tests/test_calculus_part20.py` with coverage: **5 passed**, **91.42% branch+line coverage** (`calculus.py`).
- Combined regression suite (`test_calculus_part20.py`, `test_lhopital_pedagogy.py`, `test_derivation.py`, `test_function_analysis.py`, `test_sequences_series_part19.py`, `test_public_api.py`, `test_isolated.py`, `test_engine_only_split.py`): **45 passed**.
- `mypy`, `pyright`, and `ty check` (`calculus.py`, `derivatives.py`, `sympy_conversion.py`, `test_calculus_part20.py`): 0 errors, 0 warnings.
- `poetry check --strict` and `git diff --check`: passed.
