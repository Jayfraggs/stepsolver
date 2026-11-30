# Part 22 Report — Power Series, Taylor, ODEs, Parametric & Polar Calculus

## Built

- **Power series & Taylor/Maclaurin module** ([`power_series.py`](../../src/stepsolver/derivation/power_series.py)):
  - Registered `KNOWN_MACLAURIN_SERIES` (`exp`, `sin`, `cos`, `geometric`, `ln1p`, `atan`, `binomial`).
  - `taylor_series_steps`: computes derivative tables $f^{(k)}(a)/k!$, builds polynomial terms, optional Lagrange remainder bound $|R_n(x)| \le \frac{M}{(n+1)!}|x-a|^{n+1}$, and verifies against `sp.series`.
  - `power_series_convergence_steps`: Ratio/Root Test for radius $R \in \{0, \text{positive}, \infty\}$ plus endpoint tests via Part 19 `test_series_convergence` returning closed/half-open/open intervals.
  - `power_series_operation_steps`: term-by-term substitution, differentiation, and integration ($\int_0^x$), checked against `sp.series`.
- **ODE solver & Euler/RK4 numerics** ([`odes.py`](../../src/stepsolver/derivation/odes.py)):
  - `solve_ode_steps`: parses compact (`y'`, `y''`, `dy/dx`) and SymPy ODE syntax; solves 1st-order (`separable`, `linear`, `exact`, `homogeneous`, `bernoulli`) and 2nd-order constant-coefficient linear ODEs (`homogeneous`, `undetermined_coefficients`, `variation_of_parameters`); rejects nonlinear 2nd-order ODEs upfront as `UnsolvedResult(reason_code="unsupported")` without SymPy Lie-group hangs; verifies every solution with `sp.checkodesol`.
  - `solve_ode_ivp_steps`: solves constants $C_1[, C_2]$ from initial conditions and re-verifies residual $= 0$.
  - `euler_rk4_steps`: Euler ($O(h)$) and RK4 ($O(h^4)$) numerical integrators labelled `approximate` using `ApproximateNumber` and `VerificationMethod.NUMERIC_SAMPLING`; direction fields reuse Part 15 [`Solver.graph_direction_field`](../../src/stepsolver/solver.py).
- **Parametric & polar calculus** ([`parametric_polar.py`](../../src/stepsolver/derivation/parametric_polar.py)):
  - `parametric_calculus_steps`: $dy/dx$, $d^2y/dx^2$, tangent lines, and arc length via Part 21.
  - `polar_calculus_steps` and `polar_plot_scene`: polar slope $dy/dx$, area $\frac{1}{2}\int r^2 d\theta$, arc length $\int \sqrt{r^2 + (r')^2} d\theta$, and Part 15 `graph_polar`.
  - `parameterize_curve_steps`: parameterizes `line`, `circle`, `ellipse`, and `function` curves returning both exact formulas and Part 15 `GraphScene` plots.

## Tests added (ids)

- `tests/test_part22.py` (4 test functions):
  - `test_taylor_maclaurin_coefficients_endpoints_and_operations`
  - `test_odes_analytic_ivp_numeric_order_and_direction_field`
  - `test_parametric_polar_and_parameterizations`
  - `test_part22_edge_and_error_branches`

## Measured timings (warm, local VM, mean of 3 calls)

- `taylor_series(exp(x), order=4, bound)`: `134.16 ms`
- `power_series_convergence(1/n)`: `118.96 ms`
- `solve_ode(y'' - 3y' + 2y = 0)`: `478.33 ms`
- `solve_ode_ivp(y' - 3y = 0)`: `300.89 ms`
- `solve_ode_numeric(rk4)`: `3.56 ms`
- `parametric_calculus(3cos, 3sin)`: `459.80 ms`

## Verification & quality checks

- `tests/test_part22.py` with coverage: **4 passed**, **92.95% branch+line coverage** (`odes.py` 90%, `parametric_polar.py` 96%, `power_series.py` 94%).
- `mypy`, `pyright`, and `ty check` (`power_series.py`, `odes.py`, `parametric_polar.py`, `test_part22.py`): 0 errors, 0 warnings.
- Combined regression run with Part 23 and core suites (`71 passed`), `poetry check --strict`, and `git diff --check`: passed.
