# Capability matrix

This matrix records the current established capability families from the existing tests and README
syntax table.

| Topic family | Status | Evidence |
|---|---|---|
| Algebra / rational expressions | demonstrated | `tests/test_domain_algebra_constraints.py`, `tests/test_mathsteps_regressions.py` |
| Polynomials / polynomial division | demonstrated | `tests/test_algebra_polynomials_combinatorics.py`, `tests/test_domain_algebra_constraints.py` |
| Combinatorics / counting | demonstrated | `tests/test_algebra_polynomials_combinatorics.py`; factorial, permutation, combination operations |
| Calculus | demonstrated | README syntax table; `tests/test_derivation.py`, `tests/test_lhopital_pedagogy.py` |
| Systems / equations | demonstrated | README syntax table; `tests/test_derivation.py`, `tests/test_domain_regressions.py` |
| Numerical solving | demonstrated | README syntax table; `tests/test_numeric_solver.py` |
| Domain reasoning | demonstrated | `tests/test_domain_algebra_constraints.py`, `tests/test_domain_regressions.py` |
| Complex numbers | demonstrated | `tests/test_complex_numbers.py`, `tests/test_domain_algebra_constraints.py` |
| Parser / input handling | demonstrated | `tests/test_parser.py`, `tests/test_mathjson.py` |
| Formatting / serialization | demonstrated | `tests/test_formatter.py`, `tests/test_result_serialization.py` |
| Pedagogy / explanation quality | partial | `tests/test_pedagogy.py`, `tests/test_fuzz_pedagogy.py` |
| Integral families | partial | `tests/test_derivation.py` and integration-focused derivation tests |
| Series / sums | partial | `tests/test_derivation.py`, `tests/test_real_log_antiderivatives.py` |
| Matrix operations | partial | matrix-related derivation and solver tests |
| Differential equations | partial | `tests/test_identity_nsolve_dsolve_syntax.py` |
| Number theory | partial | README syntax table and targeted solver tests |
| Limits / L'Hôpital | demonstrated | README syntax table; `tests/test_lhopital_pedagogy.py` |
| Transforms | not established | listed in README syntax table, but not yet captured as dedicated tests |
| Geometry / vectors | not established | not present in current test suite or README matrix |
| Statistics | not established | not present in current test suite or README matrix |
| Graph / function analysis | not established | not present in current test suite or README matrix |
| Units | partial | `tests/test_units.py` exercises exact conversion API and dimensional consistency |
| Visual scenes / graph engine | not established | not present in current test suite or README matrix |
| Linear programming | not established | not present in current test suite or README matrix |
| Multi-method derivations | demonstrated | `tests/test_multi_method_framework.py` (quadratics, GCD/LCM, Newton) |
| Solution-set model | demonstrated | `tests/test_solution_set_model.py`; finite, empty, universal, parametric, complex, interval and compound variants |
| Equations / extraneous roots | demonstrated | `tests/test_domain_regressions.py`, `tests/test_derivation_families_prompt9.py`, `tests/test_solver.py` |
| Linear / nonlinear systems | demonstrated | `tests/test_solver.py`, `tests/test_derivation_families_prompt9.py` |
| Inequalities | demonstrated | `tests/test_inequalities_part11.py`, `tests/test_valid_results_inequalities_integrals.py` |
| Trigonometry / angles | demonstrated | `tests/test_trigonometry_angles.py`, exact sin/cos/tan, angle classification, triangle and SSA APIs |
| Function analysis | demonstrated | `tests/test_function_analysis.py`; domain, roots, evaluation, composition, inverse and CLI analyze |
| Graph engine core | demonstrated | `tests/test_graph_engine.py`; scene sampling, poles/holes, SVG/JSON export and CLI |
| Benchmark & performance harness | demonstrated | `make bench`, `src/stepsolver/benchmark.py`, `tests/test_benchmark_part27.py`, [`docs/reports/part27.md`](reports/part27.md); deterministic JSONL suites (`benchmarks/core_suite.jsonl`, `benchmarks/v2_stress_141.jsonl`, `benchmarks/hard_adversarial_89.jsonl`), per-category accuracy/step-verification/RO-vs-full latency/`tracemalloc`/cold-vs-warm metrics, socket guard, CI regression gate, Photomath CSV template, and explicit unsupported probes (`transforms`, `integer_programming`, `statistics_inference_extras`) |
| Public API, CLI & JSON contract | demonstrated | `stepsolver` (`__init__.py`, `api.py`, `cli.py`, `schemas.py`, `tests/test_part28_api_cli_schemas.py`, [`docs/embedding.md`](embedding.md), [`docs/schemas/`](schemas/), [`docs/reports/part28.md`](reports/part28.md)); `solve|explain|preview|analyze_function|graph|convert|practice|hint|check_step|format_latex|clear_caches`, `SolveOptions`, `to_payload()` (`schema_version=1`, SymPy/nonfinite stripped), CLI `solve|explain|preview|analyze|graph|convert|practice|bench` |


## Programmatic Capability Matrix (`stepsolver.capabilities()`, v0.2.0)

Call `stepsolver.capabilities()` (schema [`capabilities.schema.json`](schemas/capabilities.schema.json)) to inspect `schema_version`, `engine_version` (`0.2.0`), `DEFAULT_ISOLATED_LIMITS`, and the 41 boolean `features` flags enforced by executable test probes:

- **Enabled (`true`) in `0.2.0`**: `arith`, `fraction`, `mixed_number`, `power`, `root`, `percent`, `pi_e`, `infinity`, `abs`, `factorial`, `inequality`, `equation`, `system`, `log`, `ln_exp`, `trig`, `trig_reciprocal`, `trig_inverse`, `hyperbolic`, `hyperbolic_inverse`, `degrees`, `dms`, `sign`, `subscript`, `limit`, `limit_one_sided`, `derivative`, `derivative_var`, `derivative_nth`, `integral`, `integral_definite`, `sum`, `ode`, `combinatorics`, `complex`, `conjugate`, `matrix`, `determinant`.
- **Disabled (`false`) in `0.2.0` (fail cleanly as `ParseError` or typed `UnsolvedResult`)**: `function_def`, `list`, `sequence`.

### Numeric Literal & Angle Syntax / Precedence (Prompt A)

- **Percent (`%`)**: Postfix operator binding tighter than `^` (at postfix-primary level, same as `!`), so `50%^2 == (50%)^2 == 1/4` and `50^2% == 50^(2%) == 50^(1/50)`. Lowered to `x / 100`. Combining `%` and `°` without parentheses (e.g. `30%°`) or stacking `50%%` without parentheses raises `ParseError`.
- **Mixed numbers (`W n/d`)**: Whitespace-separated `<int> <int>/<int>` literal parsed before implicit multiplication (`2 1/3` -> `2 + 1/3`, while `2(1/3)` and `2*1/3` remain multiplication). Leading `-` wraps the full mixed number (`-2 1/3` -> `-(2 + 1/3)`).
- **Degrees (`°` / `deg`) & DMS (`d° m′ s″`, `d° m' s"`, `dd mm ss`)**: Exact `Rational` conversion `(expr) * pi / 180` and `(d + m/60 + s/3600) * pi / 180` (with carries handled algebraically). `SolveOptions.angle_mode` / `preview(..., angle_mode=...)` accepts `"rad"`/`"RADIANS"` (default) and `"deg"`/`"DEGREES"` (converting unmarked forward trig arguments while preserving explicit `°`/`deg`/DMS markers). Preview payloads offer degree-formatted `alternative_latex` for rational `pi`-multiple outputs originating from degree/DMS input.
