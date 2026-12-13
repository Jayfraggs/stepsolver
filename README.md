<div align="center">

# ∬ StepSolver

### A typed symbolic solver with worked steps.

<img src="docs/assets/stepsolver-banner.jpg" width="760" alt="StepSolver illustration showing a robot solving 3x + 5 = 20 step by step up three stairs to x = 5">

</div>

<div align="center">

[Run it locally](#run-it) · [Syntax](#syntax)

[![Python 3.12–3.14](https://img.shields.io/badge/Python-3.12%E2%80%933.14-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Poetry](https://img.shields.io/badge/Poetry-managed-60A5FA?logo=poetry&logoColor=white)](https://python-poetry.org/)
[![types: strict](https://img.shields.io/badge/types-strict-2F855A)](#checks)
[![coverage: 90%+](https://img.shields.io/badge/coverage-90%25%2B-7C3AED)](#checks)
[![License: MIT](https://img.shields.io/badge/License-MIT-2F855A.svg)](LICENSE)

</div>

StepSolver accepts ASCII, calculator symbols, or MathJSON, parses expressions into its own typed AST, and returns checked, step-by-step mathematical derivations alongside visual scenes, graphing, learning aids, and versioned JSON payloads.

<p align="center">
  <img src="docs/assets/solver-example.png" width="920" alt="StepSolver solving the integral of x times e to the x using integration by parts">
</p>

## Run it

StepSolver supports Python 3.12 through 3.14 and uses Poetry.

This repository is the engine branch (`main` / `V2-implementation`). The browser UI is kept on a separate `web-runtime` branch so the library core has no web-framework dependencies (only SymPy at runtime).

For development from a clone:

```console
git clone https://github.com/Jayfraggs/stepsolver.git
cd stepsolver
poetry install
```

Use the CLI across all 8 subcommands (`solve`, `explain`, `preview`, `analyze`, `graph`, `convert`, `practice`, `bench`):

```console
poetry run stepsolver solve "solve(x^2 - 4 = 0, x)" --domain complex --json
poetry run stepsolver preview "factor(x^2 - 1)" --json
poetry run stepsolver explain "integrate(x*exp(x), x)" --json
poetry run stepsolver analyze "x^2 - 4" --json
poetry run stepsolver graph "x^2 - 1" --svg out.svg
poetry run stepsolver convert "5 km" m --json
poetry run stepsolver practice --topic linear_equation --difficulty medium --seed 1 --json
poetry run stepsolver bench --repeats 3
```

## Capabilities overview (V2 Engine)

StepSolver covers both the functional top-level API (`solve`, `preview`, `explain`, `analyze_function`, `graph`, `convert`, `practice`, `hint`, `check_step`, `parse`, `format_ascii`, `format_latex`, `clear_caches`) and the rich `Solver` class methods:

| Domain | Capabilities & Highlights | Documentation |
| --- | --- | --- |
| **Core, Modes & Errors** | `SolveOptions` (`domain`, `mode="RESULT_ONLY"`, `precision`, `include_scenes`, `time_budget_ms`), `preview`/`explain` lazy steps, structured `ExactResult` / `NumericResult` / `UndefinedResult` / `DivergentResult` / `SingularMatrixResult` / `UnsolvedResult`, `error_payload()`, `sanitize_json_value()` | [embedding.md](docs/embedding.md) |
| **Numbers, Units & Complex** | Exact rationals/surds/decimals, scientific notation, modular arithmetic, deterministic unit registry & dimensional conversion (`convert`), complex rectangular/polar/conjugate/argument/nth-roots (`complex_*`) | — |
| **Algebra, Equations & Inequalities** | Polynomial division & factoring, combinatorics (`binomial`, `permutations`, `combinations`), multi-method quadratic/system/numeric derivations, solution-set model (`Finite`, `Empty`, `Universal`, `Parametric`, `Interval`, `Compound`), extraneous-root checking, relation checking (`simplify(a = b)` / `<`) | [capability-matrix.md](docs/capability-matrix.md) |
| **Trigonometry & Function Analysis** | Exact trig (`trig_exact`), degree/radian/DMS `angle_info`, triangles & SSA ambiguity (`solve_triangle`, `solve_ssa`, `right_triangle`, `special_triangle`), domain/range/intercepts/roots/extrema/asymptotes/symmetry/composition/inverses (`analyze_function`) | [capability-matrix.md](docs/capability-matrix.md) |
| **Linear Algebra & Matrices** | Add/subtract/scale/multiply/power, determinant, inverse, rank, RREF, transpose, trace, LU decomposition (`matrix_lu`), eigenvalues & eigenvectors, nullspace, linear independence, span membership, linear systems (`solve_linear_system_matrix`, `matrix_solve_equation`) | [capability-matrix.md](docs/capability-matrix.md) |
| **Vectors & Geometry** | 2D/3D dot/cross/scalar triple/projection/direction cosines/angle, 2D line forms & intersections, circles/tangents, conic & quadric classification (`identify_conic_with_steps`, `classify_quadric`), point transforms, typed plane/solid/composite mensuration & geometry proofs (`plane_figure`, `solid_geometry`, `prove_geometry`) | [geometry-formulas.md](docs/geometry-formulas.md) |
| **Sequences, Series & Calculus** | Arithmetic/geometric/telescoping sums, recurrences (`solve_linear_recurrence`), convergence tests (`test_series_convergence`), Taylor series & remainder bounds (`taylor_series`), derivatives, implicit diff, L'Hôpital & one-sided limits, continuity, indefinite/definite/improper integrals, arc length, area between curves, volumes of revolution, parametric/polar calculus | [series-convergence-tests.md](docs/series-convergence-tests.md) |
| **Differential Equations** | Symbolic 1st/2nd+ order ODEs & IVPs (`solve_ode`, `solve_ode_ivp`, `dsolve`) and numerical Euler/RK4 solvers (`solve_ode_numeric`) | [capability-matrix.md](docs/capability-matrix.md) |
| **Statistics, Probability & LP** | Descriptive stats, linear regression & correlation, probability rules, discrete/continuous distributions, z/t confidence intervals (`confidence_interval_z_t`), 2D graphical & simplex linear programming (`solve_lp`, `graph_feasible_region`) | [stats-scope.md](docs/stats-scope.md) |
| **Graph Engine & Visual Scenes** | 2D/3D function, implicit (marching squares), parametric, polar, piecewise, conic, inequality region, direction-field, complex-plane, and vector plots (`GraphScene`, `NumberLineScene`, `graph_svg`/`graph_json`), plus pedagogical visuals (`FractionBarScene`, `AlgebraTilesScene`, `EquationBalanceScene`, `GraphTransformationScene`, `GeometryConstructionScene`, `StepAnimation`) | [graph-engine.md](docs/graph-engine.md), [graph-scene-format.md](docs/graph-scene-format.md), [scene-format.md](docs/scene-format.md) |
| **Learning Aids** | 3-level contextual hints (`hint`), misconception-aware step checking (`check_step`), seeded practice generation (`practice`), local SQLite mastery & spaced review (`ProgressStore`) | [learning-api.md](docs/learning-api.md) |
| **Benchmarks & JSON Contracts** | Offline deterministic JSONL benchmark harness (`stepsolver.benchmark`, `make bench`), per-category accuracy/step/timing/`tracemalloc` reports, versioned `schema_version = 1` Draft 2020-12 JSON Schemas | [docs/schemas/](docs/schemas/), [docs/benchmarks/](docs/benchmarks/), [CHANGELOG.md](CHANGELOG.md) |

## Python API

The steps shown by downstream frontends come directly from the library result. Consumers do not infer or rewrite derivations.

Top-level entrypoints (`solve`, `preview`, `explain`, `analyze_function`, `graph`, `convert`, `practice`, `hint`, `check_step`, `parse`, `format_ascii`, `format_latex`, `clear_caches`) accept `SolveOptions`, and result/scene/learning dataclasses expose `.to_payload()` returning `schema_version`-stamped JSON-safe dictionaries with zero SymPy or non-finite (`NaN`/`Infinity`) leakage:

```python
from stepsolver import ExactResult, SolveOptions, clear_caches, format_latex, preview, solve

prev = preview("integrate(x*exp(x), x)")
result = solve("integrate(x*exp(x), x)", options=SolveOptions(time_budget_ms=2000))

if isinstance(result, ExactResult):
    payload_dict = result.to_payload()
    print(format_latex(result))
    for step in result.steps:
        print(step.rule, step.explanation)
        print(step.verification.method.value, step.verification.detail)

clear_caches()
```

For cross-process (`stepsolver-isolated`) and C-API embedding rules, see [`docs/embedding.md`](docs/embedding.md); versioned JSON Schemas live under [`docs/schemas/`](docs/schemas/) and benchmark metrics under [`docs/benchmarks/`](docs/benchmarks/).

### Numerical root finding

`Solver.nsolve` is the explicit real-domain numerical root finder. Pass an equation or a residual and a variable; a starting guess is optional for polynomials, but required for a general transcendental equation.

```python
from stepsolver import NumericResult, Solver, format_expression

result = Solver().nsolve("cos(x) = x", var="x", guess=0.7)

assert isinstance(result, NumericResult)
print(format_expression(result.value.roots[0]))
print(result.value.tolerance)
for step in result.steps:
    print(step.rule, step.explanation)
```

The first-class query form is equivalent:

```python
result = Solver().solve("nsolve(cos(x) = x, x, 0.7)")
```

`guess` may be an integer, float, exact fraction, or numeric string. Without a guess, a polynomial residual uses real-root isolation; a general transcendental residual returns an `UnsolvedResult` that asks for a guess. The numerical path solves over the real domain only, rejects complex candidates, verifies every returned root by substitution, uses a residual tolerance of `1e-12`, and bounds Newton's method to 50 iterations. Results carry a `NumericRootsValue` with the tolerance and a `NumericResult` with the method and residuals. `Solver.solve(...)` keeps its existing symbolic behavior; use `nsolve` when a decimal answer is intended.

### Choose a solution domain

Exact `solve` queries accept an optional `domain` keyword. Omitting it preserves the existing behavior; pass `"real"` or `"complex"` to make the ambient number domain explicit. A parsed query can carry the same choice through `Query.domain`.

```python
from stepsolver import SolutionDomain, Solver

solver = Solver()
real_result = solver.solve("solve(x^2 + 4 = 0, x)", domain="real")  # No solution
complex_result = solver.solve("solve(x^2 + 4 = 0, x)", domain=SolutionDomain.COMPLEX)
```

Without a domain, isolated polynomial equations keep the documented complex-root default.

### Parse first, solve later

The parser produces StepSolver's own immutable AST. A parsed `Query` can be inspected, stored, or passed to a solver.

```python
from stepsolver import Operation, Solver, parse

query = parse("limit(sin(x)/x, x, 0)")

assert query.operation is Operation.LIMIT
print(query.arguments)

result = Solver().solve(query)
```

### Choose a symbolic backend

`Solver` is the orchestration layer. `SymbolicBackend` is its engine contract, and `SympyBackend` is the included implementation.

```python
from stepsolver import Solver, SymbolicBackend, SympyBackend

backend: SymbolicBackend = SympyBackend()
solver = Solver(backend=backend)
result = solver.solve("factor(x^2 - 1)")
```

The main abstractions are:

| Layer | Public API | Purpose |
| --- | --- | --- |
| Notation | `parse`, `parse_expression`, `parse_mathjson` | Convert ASCII or MathJSON into the custom AST |
| Query model | `Query`, `Operation`, `Expression` | Represent mathematical intent without SymPy objects |
| Orchestration | `Solver`, functional entrypoints (`stepsolver.api`) | Accept source text or a parsed query and invoke an engine or domain solver |
| Engine boundary | `SymbolicBackend`, `SympyBackend` | Isolate symbolic computation behind a typed protocol |
| Domain result | `SolveResult`, `SolutionStep`, `StepNote` | Return answers, derivations, explanations, and verification |
| Numerical result | `NumericResult`, `NumericRootsValue` | Carry approximate real roots, residuals, and tolerance |
| Graphs & visuals | `GraphScene`, `NumberLineScene`, `VisualScene` | Emit renderer-neutral plots, SVG/JSON, and pedagogical visual scenes |
| Learning | `hint`, `check_step`, `practice`, `ProgressStore` | Provide progressive hints, step feedback, practice, and mastery tracking |
| Presentation & schemas | `solve_payload`, `SolvePayload`, `schemas.py` | Render ASCII/LaTeX and enforce `schema_version=1` JSON Schema contracts |

## Syntax

ASCII query input uses explicit operators (write `2*x`, not `2x`; `parse_expression(..., allow_implicit_multiplication=True)` and calculator normalization helpers handle Unicode glyphs `× ÷ − π ∞ ≤ ≥ ≠ ° ² ³` in UI expressions). Constants include `pi`, `e`, `i`, and `oo`.
Supported functions include `sin`, `cos`, `tan`, `sec`, `csc`, `cot`, `asin`, `acos`, `atan`, `asec`, `acsc`, `acot`, `sinh`, `cosh`, `tanh`, `sech`, `csch`, `coth`, `asinh`, `acosh`, `atanh`, `asech`, `acsch`, `acoth`, `exp`, `sqrt`, `abs`, `sign` (`sgn(x)` alias), `conjugate` (`conj(z)` alias), `re` (`real(z)` alias), `im` (`imag(z)` alias), `arg`, `factorial`, `gamma`, `erf`, `binomial`, `combinations`, `permutations`, `log` (`ln(x)` alias), and `root`. Unknown function names are rejected instead of being echoed back as a result. Calculus operations may use single-letter abstract functions such as `f(x)` or `y(x)`.

| Area | Query Operations |
| --- | --- |
| Algebra & combinatorics | `simplify`, `expand`, `factor`, `cancel`, `apart`, `solve`, `solve_inequality`, `binomial`, `permutations`, `combinations` |
| Calculus | `diff`, `integrate`, `contour_integrate`, `limit`, `series` |
| Sums and products | `sum`, `product` |
| Matrices | `matrix`, `det`, `inverse`, `rank`, `rref`, `eigenvalues`, `eigenvectors`, `transpose`, `trace`, `nullspace`, `lu`, `matrix_solve`, `linear_independence` |
| Transforms | `laplace`, `inverse_laplace`, `fourier`, `inverse_fourier` |
| Differential equations and recurrences | `dsolve`, `rsolve` |
| Number theory | `gcd`, `lcm`, `is_prime`, `prime_factors` |
| Lists and sequences | `mean`, `median`, `mode`, `min`, `max`, `sum_list`, `sequence_next` |
| Numerical work | `numeric`, `nsolve` |

Contour integrals use an explicit parameterized path:

```text
contour_integrate(1/z, z, exp(i*t), t, 0, 2*pi)
```

Additional domains (coordinate/plane/solid geometry, vectors, statistics/probability, linear programming, unit conversions, graphing, visual scenes, and learning aids) are exposed via [`Solver`](src/stepsolver/solver.py), top-level functions in [`stepsolver`](src/stepsolver/__init__.py), and the CLI subcommands above.

## How it is put together

- The ASCII and MathJSON parsers produce the same custom AST.
- SymPy performs symbolic computation behind an adapter (`SympyBackend`), while specialized derivation modules build step-by-step classroom methods.
- Derivations return verified `SolutionStep`s with `schema_version = 1` payloads, optional pedagogical `VisualScene`s, and `GraphScene`s.
- The CLI, Python API, and isolated worker render the same result model as ASCII, LaTeX, SVG, or schema-validated JSON.

SymPy objects do not leak into the public API. If the backend leaves an operation unevaluated, StepSolver reports that instead of presenting it as an answer.

## Checks

```console
poetry run ruff check .
poetry run mypy src/stepsolver/__init__.py src/stepsolver/api.py src/stepsolver/schemas.py src/stepsolver/cli.py src/stepsolver/presentation.py src/stepsolver/graph_model.py src/stepsolver/benchmark.py src/stepsolver/learning.py src/stepsolver/scenes.py src/stepsolver/formatter.py src/stepsolver/latex.py tests/test_part28_api_cli_schemas.py tests/test_benchmark_part27.py
poetry run pyright
poetry run ty check
poetry run pytest --no-cov -q
poetry check --strict
```

## Status

Experimental research & educational symbolic engine. Supported operations and derivation coverage are tracked in [`docs/capability-matrix.md`](docs/capability-matrix.md), [`docs/benchmarks/`](docs/benchmarks/), [`docs/reports/`](docs/reports/), and the test suite (`tests/`).

## License

StepSolver is available under the [MIT License](LICENSE).
