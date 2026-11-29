# Part 32 — `verify_candidate` (B9) — required before the app enables its LLM fallback

**Branch:** `app-integration` only (see `00_BRANCH_SETUP.md`).

**Goal:** the engine checks a proposed answer so a "verified" badge is trustworthy. **Depends on:** 02, 30, 33.
**Reference:** work list B9, D7.

## API
`verify_candidate(problem, candidate, *, kind=None) -> {verified: True|False|None, method, detail}`.
`candidate` is `{result_ascii}` in the engine's own ASCII syntax (do not rely on LaTeX parsing).

## Method per operation
solve -> substitute back into the original equation (**soundness only**, D7: return `None` plus a note unless
completeness is provable, e.g. polynomial degree count); indefinite integral -> differentiate the candidate and
compare with the integrand; definite integral -> numeric quadrature; diff/evaluate/simplify ->
`expressions_equivalent`, else numeric sampling at >=5 points avoiding poles/branch cuts; limit -> numeric approach
from both sides; sum -> compare with a finite sum when bounded; ODE -> `checkodesol`; matrix/det -> exact comparison.

## Rules
- **Never returns `True` on an exception or timeout** (returns `None`). Tolerance: mp.dps = 30, relative 1e-9.
- Reuse `SympyVerifier`/`Verification`/`VerificationMethod`; add the `numeric_sampling` method (Part 02).
- Never raises; follows the same limits and error mapping as `solve_json`; add `verify_json` for workers.

## Tests
For every golden case: a deliberately wrong candidate (value + 1, sign flip, missing root) returns `False`;
equivalent forms (`(x-2)(x+2)` vs `x^2-4`, antiderivative with a different constant) return `True`; exceptions and
unparseable candidates return `None`.

## Acceptance
Adversarial test suite green; the capability matrix lists per-operation verification coverage.
