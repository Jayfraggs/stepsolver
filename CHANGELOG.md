# Changelog

All notable changes to the `stepsolver` engine are documented in this file.

## [0.2.0] - 2026-12-03

### Contract changes
- **Typed failure codes & additive payload fields (`Issue 7`)**: Added `ReasonCode` (`StrEnum`) exported at package top level alongside `UnsolvedResult.reason_code`, and added additive optional `reason_code: str | None` and `subexpression: Expression | None` on `UndefinedResult` (serialized as nullable `subexpression` in `SolvePayload`; `SCHEMA_VERSION` stays `1`). Added nullable `position: int | None` on `error_payload` and CLI error output.
- **Boundary separation (`Issue 7`)**: Unsupported function calls, bad arity/argument types, size/depth limit hits (`limit_exceeded`), and internal execution/verification failures now return typed `UnsolvedResult`/`UndefinedResult` values cleanly with suggestions, while syntax errors (`ParseError`) and caller API/target-variable errors (`QueryError`) remain exceptions.
- **Poles & strict real-domain semantics (`Issues 1, 2`)**: Trig/gamma/factorial/logarithm poles and `0^0` return `UndefinedResult` (`>= 3` steps with inline math) instead of leaking `zoo`/`nan` or verification failures. Explicit `domain="real"` strictly rejects complex intermediates and out-of-domain inputs while honoring the real odd-denominator root convention (`(-8)^(1/3) = -2`); omitted `domain` defaults remain pinned (`solve` polynomials over C, `solve_inequality` over R, scalar simplify allowing C unless constrained).
- **Unified relation routing (`Issue 12`)**: `solve(<inequality>, x)`, `!=` relations, identical relations (`x <= x -> all real numbers`, `x != x -> No solution`), and chained inequalities (`a < f(x) <= b`) route through exact set/inequality solvers; non-equality relations are rejected by `_solve_equations` and mixed multi-variable relation systems return `UnsolvedResult("unsupported_operation")`.
- **Versioning & capabilities (`Issue 8`)**: Exposed `stepsolver.__version__`, `stepsolver.capabilities()`, and [`docs/schemas/capabilities.schema.json`](docs/schemas/capabilities.schema.json); enabled `sign`, `conjugate`, `trig_reciprocal`, `hyperbolic`, `hyperbolic_inverse` feature flags alongside executable verification probes.
- **Complex holomorphicity contract (`Issue 4`)**: Added `ReasonCode.NON_HOLOMORPHIC` (`non_holomorphic`) and `NonHolomorphicError` for non-complex-differentiable operators (`conjugate`, `re`, `im`, `arg`).
- **Additive presentation & audit fields (`Issues 10, 11`)**: Exposed optional `solution_set` on `SolvePayload` (`docs/schemas/solve.schema.json`) populated from inequality interval sets (`IntervalSolutionSet`), and added additive optional `kind` / `focus` on `SolutionStep` (serialized on `StepPayload` as `kind`, `focus_ascii`, `focus_latex`) plus `stepsolver.step_audit` (`BANNED_STEP_RULES`, `audit_result`) and the CLI `--audit` flag; `SCHEMA_VERSION` stays `1`.
- **Internal leak classification (`Issue 11`)**: SymPy `AccumBounds` now map to `DivergentResult(NONFINITE)` and unevaluated internal objects (`Piecewise`, `Integral`, `Sum`, `Limit`, `Dummy`, `RootOf`, `ImageSet`, `ConditionSet`) map to `UnsolvedResult(NO_CLOSED_FORM)` with user-facing messaging.

### Changed
- **Performance & lazy-import fixes (`Issue 9`)**: Fixed PEP 562 lazy-loader submodule shadowing for `capabilities`/`graph` (~60 ms `import stepsolver` without loading SymPy), increased `DEFAULT_STAGE_TIME_BUDGET_MS` to `10_000`, and removed quadratic/simplification bottlenecks across piecewise sign resolution, AST scalar inspection, inverse-hyperbolic equivalence (`fast_equivalence`), shifted/alternating p-series matchers, and symbolic-product `RisingFactorial` simplification.
- **Printers & series/complex formatting (`Issue 11`)**: Folded `+ -` / `- -`, redundant unit factor, and `^1` artifacts in ASCII output; expanded `_NAMED_FUNCTIONS`, two-argument `\log_{b}`, pulled-out fraction minus signs, relation/text formatting, and `format_solution_set_latex`/`format_solution_set_ascii` in LaTeX/ASCII formatters; ordered series terms before `O(...)` and real terms before imaginary terms in complex expressions.
- **Derivation quality & zero-fallback coverage (`Issue 10`)**: Retired generic fallback rules (`Apply algebraic identities`, `Check exact equivalence`, `Compute exact result`, `Verify the exact result`) and expanded classroom derivations for reciprocal/hyperbolic/Euler/modulus/sign/radical identities (`trig_identities.py`), combinatorial ratios & identities (`combinatorics.py`), finite & symbolic products (`products.py`), symbolic-bound & Mercator log sums (`sums.py`, `sums_series.py`), and `oo/oo` L'Hôpital, radical-conjugate, asymptote, and `u = 1/x` limit strategies (`limits_lhopital.py`, `limits.py`).
- Upgraded antiderivative verification (`SympyVerifier`) with certified multi-precision breakpoint-interval differentiation checks (`verify_antiderivative_on_real_intervals`), positive-parameter differentiation support, Risch `NonElementaryIntegral` rejection in `contains_unevaluated_operation`, and real-domain inverse-secant antiderivative recognition (`asec(|u|/k) + C`), removing internal "symbolic backend" terminology from user-facing messages.
- **Mathematical capability expansion (`Issues 13, 3, 4, 5, 6`)**:
  - Unified built-in function registration in a declarative `FunctionSpec` registry (`stepsolver.functions`) with LaTeX, MathJSON, SymPy, and `factorial`/`gamma` combinatorics derivations.
  - Added certified multi-precision interval constant comparison and `sign`/`sgn` simplification, differentiation (`2*DiracDelta` at jumps cleanly rejected on real-valued distribution checks / piecewise calculus), integration (`abs`/sign splits), and equation/inequality case-splitting (`certified.py`, `sign_rules.py`).
  - Implemented `conjugate`/`re`/`im`/`arg` simplification, quotient `a + bi` normalization, and 60-digit rational-`\pi` argument recognition (`complex_rules.py`).
  - Added bounded exact constant normalizer (`exact_constants.py`) for denominator radical rationalization (`sec`/`csc(pi/12, pi/8)`), radical denesting, trig-of-inverse-trig reductions, arctangent linear combinations, hyperbolic functions of rational logs, and real logarithmic inverse-hyperbolic forms with classroom derivations.
  - Completed derivative-vs-antiderivative table parity (`trig_reciprocal`, `hyperbolic`, `inverse_hyperbolic` with linear substitution and exponential fallback), parametric-`a` / completing-the-square quadratic integrals (`integrals_table.py`), and infinite-series convergence/divergence classification wiring (`SQ19` `sum(1/sqrt(k), k, 1, oo) -> DivergentResult`).

## Unreleased (V2 Engine Implementation)

### Added
- **Numeric Literal Extensions (`Prompt A`)**:
  - Enabled `percent` (`%` postfix operator binding at postfix-primary level before `^`: `50%^2 = 1/4`, `50^2% = 50^(1/50)`), `mixed_number` (whitespace-separated `W n/d` parsed grammatically as `W + n/d`, distributing unary `-` over the full mixed number), `degrees` (`°` / postfix `deg` lowered at AST level via exact `Rational` `pi/180` arithmetic; dead regex in `_normalize_input` removed), and `dms` (`d° m′ s″`, ASCII `'`/`"`, and `dd mm ss`).
  - Wired `SolveOptions.angle_mode` and `Solver.preview(..., angle_mode=...)` for `"rad"`/`"RADIANS"` and `"deg"`/`"DEGREES"`, rejecting invalid values with `QueryError`, and added degree-formatted `alternative_latex` companion output for degree/DMS inputs in `preview_payload`.
- **Structural Extensions & Multi-Row API (`Prompt B`)**:
  - Enabled `function_def`, `list`, and `sequence` capability flags (all 41 capability probes now `true`).
  - Added public `stepsolver.solve_rows(rows, ...)` and `Solver.solve_rows(rows, ...)` plus top-level `;` splitting in `Solver.solve(...)`, supporting user-defined functions (with composition, calculus/summation substitution, and removable singularity `UndefinedResult`), equation system routing, and base-case + recurrence solving (closed-form + bounded iteration capped at `DEFAULT_ISOLATED_LIMITS.finite_range_terms`).
  - Added additive nullable `row_index: int | None` on `UnsolvedResult`, `UndefinedResult`, `ParseError`, `QueryError`, `SolvePayload`, `error_payload`, and [`docs/schemas/solve.schema.json`](docs/schemas/solve.schema.json) / [`docs/schemas/error.schema.json`](docs/schemas/error.schema.json), and `ReasonCode.INVALID_INPUT`.
  - Added list simplification (`[...]` and 2D matrix delegation) and list/sequence functions (`gcd`, `lcm`, `mean`, `median`, `mode`, `min`, `max`, `sum_list`, single-list `sum([...])`, and `sequence_next`), capped at `DEFAULT_ISOLATED_LIMITS.sequence_items` (`64`).
- **Public API & Serialization (`Part 28`)**:
  - Top-level functional entrypoints `solve`, `preview`, `explain`, `analyze_function`, `graph`, `convert`, `format_latex`, `clear_caches`, `error_payload`, and `sanitize_json_value` exported cleanly in `stepsolver.__all__`.
  - Versioned `schema_version = 1` payloads across `SolvePayload`, `PreviewPayload`, `MatrixPayload`, `FunctionAnalysis`, `GraphScene`, `VisualScene` subclasses, `UnitConversionResult`, learning results (`PracticeProblem`, `HintResponse`, `StepCheckResult`, `MasteryReport`), and structured error responses; zero SymPy or `NaN`/`Infinity` leaks.
  - Shipped JSON Schema Draft 2020-12 contracts in [`docs/schemas/`](docs/schemas/) and embedding guide [`docs/embedding.md`](docs/embedding.md).
  - Expanded CLI [`stepsolver`](src/stepsolver/cli.py) with subcommands `solve`, `explain`, `preview`, `analyze`, `graph`, `convert`, `practice`, `bench` and flags `--result-only`, `--domain`, `--angle`, `--precision`, `--time-budget`, `--json`, `--svg`.
- **Offline Benchmark & Performance Harness (`Part 27`)**:
  - Deterministic JSONL benchmark harness (`stepsolver.benchmark`, `make bench`), per-category accuracy/step-verification/timing reports (`docs/benchmarks/`), cold-start & `tracemalloc` separation, offline socket guard, CI strict-accuracy regression gate, and Photomath side-by-side manual CSV template.
- **Learning Aids (`Part 26`)**:
  - 3-level non-leaking contextual `hint()`, misconception-aware `check_step()`, seeded verified `practice()` / `practice_batch()`, and local SQLite `ProgressStore`.
- **Visual Scenes (`Part 25`)**:
  - Renderer-neutral visual scenes (`FractionBarScene`, `AlgebraTilesScene`, `EquationBalanceScene`, `GraphTransformationScene`, `GeometryConstructionScene`, `NumberLineScene`, `StepAnimation`), `include_scenes` gating, semantic JSON, and deterministic SVG rendering.
- **Domain Derivations & Graph Engine (`Parts 14–24`)**:
  - Core & advanced 2D/3D graph scenes (implicit marching squares, 1D/2D inequality regions, exact half-plane clipping, conics, parametric/polar/piecewise, direction fields, sliders/keyframes), matrices/vectors/decompositions, typed geometry/formulas, sequences/series convergence tests/Taylor bounds, calculus/L'Hôpital/improper integrals/volumes, ODEs/Euler/RK4, statistics/probability/distributions/CIs, and 2D/simplex linear programming.

### Fixed
- Added missing `Number` AST import in `stepsolver.presentation._alternative_latex`.
- Guarded web-branch-only adapter imports in `tests/test_numeric_solver.py` so the full engine test suite runs without `stepsolver.browser`/`stepsolver.web`.
- Cleaned redundant unit parser branch in `Solver._parse_unit_expression`.
