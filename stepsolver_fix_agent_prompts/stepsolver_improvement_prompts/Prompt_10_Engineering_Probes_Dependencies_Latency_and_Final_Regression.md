# Prompt 10 — Engineering Probes, Lean Dependencies, Latency, and Final Regression

This is the final hardening pass for the existing StepSolver fork at revision `25b6f49c` (or current checked-out branch). Inspect the implementation and existing test/benchmark commands first. Implement changes, run tests, and produce a concise final report with evidence. Do not optimize by weakening correctness checks or altering the benchmark scorer to manufacture higher scores.

## Mission

Improve engineering-probe behavior, trim core installation dependencies, reduce symbolic hot-path latency, and verify the combined fixes from Prompts 06–09 against both benchmark suites.

## A. Engineering probes — target 1.00

The reported probe results were 1.0 on seven probes, 0.5 on two, and 0.0 on one. Address the specific cases below while preserving the public API contract.

### Heavy equation timeout

For `solve(x^25 - x - 1 = 0, x)`, the current symbolic root-finding reportedly times out attempting closed-form radicals for a high-degree polynomial.

- Add a complexity-aware route before dangerous symbolic root-solving on a univariate polynomial when degree exceeds four (or use a better evidence-based threshold if the repository has one).
- Inspect factorization first where feasible. If a factor has no supported closed-form solution, return a prompt, deterministic representation such as `CRootOf` values if supported by the result model, or a structured/clear unsupported result; do not enter a call known to hang until timeout.
- Avoid claiming that every irreducible factor above degree four has no usable representation; numerical roots or exact algebraic-root objects may be appropriate. The requirement is bounded latency and an honest answer/decline, not a simplistic degree-only claim.
- Add a test/engineering probe that verifies completion comfortably below the existing 15-second timeout and checks the returned outcome is valid for the contract.

### Unsupported operation

For an unknown call such as `frobnicate(x)`, align behavior with the project's documented API. The reported engineering probe scores an explicit `StepSolverError` / `ParseError` as a full probe pass while `UnsolvedResult` earns partial credit.

- Ensure the parser/dispatch boundary raises the documented error type for a genuinely unknown/unsupported operation instead of creating a mathematical `UnsolvedResult`.
- Do not throw for supported operations that simply have no mathematical solution.
- Verify both the engineering probe and existing `v2_stepsolver_diagnostics.py` expectations.

### Missing target variable

For `solve(x + 1 = 0, z)`, where `z` is not present in the equation, raise the documented `StepSolverError` with a clear message such as `Target variable 'z' does not appear in equation`, unless the existing API contract explicitly defines a different validated behavior. Do not misreport this as `NoSolutionValue`.

## B. Core dependency footprint — integration/env compatibility

The report states that core installation currently pulls roughly 21 third-party packages, including FastAPI/Uvicorn/Pydantic, and that the benchmark awards full dependency credit at four or fewer core dependencies.

- Inspect `pyproject.toml` and actual imports. Move web-server and other genuinely optional integrations into an optional extra (for example `stepsolver[web]`) while keeping only necessary core runtime dependencies in the base install. The target is SymPy and mpmath plus at most two other truly necessary direct dependencies, if feasible.
- Core library imports and all non-web operations must work in a clean environment installed from the core extra alone.
- Web/API functionality must continue working when the documented web extra is installed. Make the installation command and documentation clear.
- Do not remove dependencies that are actually required by core code or silently break the web service. Separate optional imports or provide clear extra-specific errors when appropriate.
- Validate dependency behavior in a clean virtual environment or the strongest available isolated test. Record actual direct dependencies counted by the benchmark and the commands used.

## C. Latency optimizations

Baseline reports identify three costly families: `integrate` (512–692 ms median), `solve_inequality` (about 162 ms), and `solve` (about 101–135 ms). Treat these as targets to measure on this machine, not guaranteed constants.

### Step-verification hot path

The current step transition verifier reportedly calls `sympy.simplify(a - b)` repeatedly.

- Implement a staged equivalence check: first cheap `expand(a - b) == 0`; next rational normalization such as `together(a - b).as_numer_denom()[0].expand() == 0`; invoke full `simplify` only when appropriate (for example expressions involving trig/log/exp) or as a bounded fallback.
- Confirm semantics are at least as correct as before: the fast path must not call unequal expressions equal, and domain-sensitive equivalence must respect original restrictions.
- Instrument or test representative expressions so the common polynomial/rational path demonstrably avoids full `simplify` when the cheap check succeeds.

### Integration fast paths

The report says SymPy integrates some expressions in 4–28 ms while StepSolver takes 512–692 ms, partly because integration or manual-integration APIs are called repeatedly during rule checks.

- Trace call counts and profiles before modifying the implementation.
- Avoid calling `sympy.integrate` or `manualintegrate` multiple times for the same expression as part of successive rule checks. Cache an operation-local result/hint where safe or dispatch once and pass the result to derivation generation.
- Add AST/pattern fast paths where correctness is straightforward for elementary polynomials, `u'/u`, `sin(a*x)`, `cos(a*x)`, and `exp(a*x)`. Respect constant factors, variable names, assumptions, and symbolic coefficients.
- Verify the final antiderivative once at the end where feasible by differentiating and checking against the integrand. Keep exceptional/domain-sensitive cases on the verified general path.
- Avoid a global unbounded cache or cache keys that ignore assumptions/domain. If caching is used, scope it to a request or use a sound, bounded strategy.

### Solve / inequality latency

- Profile `solve` and `solve_inequality` before optimization. Reuse computed parsed expressions, factors, critical points, and domain data within one request where safe.
- For polynomial inequalities, prefer the dedicated sign-chart workflow added in Prompt 07 rather than repeated general `simplify`/`solve` calls.
- Retain deterministic timeouts/resource safeguards and exactness semantics. Report before/after median latency on the same machine, same inputs, and same measurement procedure.

## D. Final combined regression and scorecard

Run the full available test set after the changes in Prompts 06–09, not only the cases listed in this prompt.

Required verification where tooling/data is available:

1. V2 Stress Suite: all 141 cases.
2. Hard & Adversarial Suite: all 89 cases.
3. Engineering probes (`bench/engineering.py`).
4. Integration/dependency checks, including a clean core install and optional web-extra smoke test.
5. Existing unit tests, parser/worker tests, diagnostics, and regression tests.
6. Latency measurements for `integrate`, `solve_inequality`, and `solve` using the same methodology as the baselines.

Do not infer that all fixes succeeded from unit tests alone. For each suite, report strict correctness, coverage, opaque/derivation statistics, latency, engineering-probe scores, adapter override rate, dependency count, and any changed metric that is available. Make clear when numbers are unavailable or incomparable.

## Global rules

- Do not hard-code benchmark IDs or their expected output values in production code.
- Do not loosen strict correctness, domain checking, verification, or scoring rules to improve headline scores.
- Do not delete the incumbent engine or alter the wider calculator/escalation architecture in this prompt; limit scope to StepSolver engineering and integration unless a tested compatibility change is unavoidable.
- Keep changes small enough to review and separate unrelated refactors from required fixes.
- If a desired fix conflicts with an existing contract, document the conflict and implement the safest compatible behavior rather than silently breaking the contract.

## Acceptance gate

- All engineering probes complete and score as expected without timeouts or false mathematical outcomes.
- Core installation is lean and optional web functionality remains installable/testable.
- Profiling shows fewer redundant symbolic calls and measurable latency improvement on the target operations without correctness regressions.
- Full V2 and Hard suites are run and summarized. Every remaining miss has a concrete explanation; no metric is invented or inferred without a run.
- Provide a final changed-files summary, test commands and results, benchmark scorecard, before/after timing methodology, and remaining limitations.
