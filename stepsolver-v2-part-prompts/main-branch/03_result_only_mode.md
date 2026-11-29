# Part 03 — Result-only mode = `preview()` (and lazy `explain`)

**Goal:** Photomath-style two-phase behaviour: show the **answer fast** (a live preview while typing),
produce steps **only when asked** (a "Show Solution" action).
**Depends on:** 02.

**Adopting existing code:** today `Solver.solve` dispatches through `sympy_backend.py` and the `derivation/`
modules, which build steps while solving.

## API
- `preview(problem, *, domain=None, angle_mode=None) -> PreviewPayload` with fields
  `status, result_latex, alternative_latex|null, reason|null, reason_code|null`. **No steps.**
  `Solver.solve(query, options)` with `options.mode = RESULT_ONLY` is the same path at the Python level.
- `explain(problem_or_result)` produces the steps later; it must reuse the cached answer and assert the explained
  final answer equals it (a mismatch is an internal-consistency failure, never a silent overwrite).
- CLI: `--result-only` and `--explain`.
- Invalid or incomplete input (this runs on every keystroke) returns a structured `invalid_input`, never an exception.

## `alternative_latex`
Decimal form with **6 significant figures**, trailing zeros stripped, only for a single scalar result that is
non-integer or irrational (`sympy_numeric.py` exists). Otherwise `null`.

## Implementation order — measure before optimising
1. First implement `preview` as a full solve that drops the steps.
2. Measure p50/p95 warm on the benchmark corpus and record both in the changelog.
3. Only if p95 exceeds **300 ms warm**, add a `with_steps=False` flag or dedicated fast result providers, family by
   family, starting with the slowest (integrals, limits, systems, series). Every family keeps both a result provider
   and an explanation provider; a family without a fast path is flagged in a test so it stays visible.

## Hard rules
- Result-only never changes the answer: `preview.result_latex == solve.result_latex` for every benchmark case, and the
  full-vs-result-only differential test runs over the whole corpus (statuses and restrictions too).
- Restrictions survive (`(x^2-1)/(x-1)` keeps `x != 1`).
- Input limits apply (the same validation as `solve`); LRU cache keyed by canonical AST + options (per process).
- `ResultView` data (primary exact form, decimal alternative, equivalent forms, solution-set type, domain,
  restrictions, `explanation_available`) maps onto the payload fields.

## Tests
Differential test; preview/solve consistency; zero step objects once fast providers exist (instrumented);
incomplete-input negatives (empty row, `2+`, `\frac{1}`); `alternative_latex` rules table; timings recorded.

## Acceptance
`preview()` exists and is documented in `docs/result-only.md`; the capability matrix has a column showing which
families have a dedicated fast path.
