# Part 33 — Golden harness and capability honesty (B10, D2, D8)

**Branch:** `app-integration` only (see `00_BRANCH_SETUP.md`).

**Goal:** "this feature works" is machine-checked, so capability flags are never guesses. **Depends on:** 29, 30.
**Reference:** work list B10, Appendix B (54 cases), D2, D8.

## Build
- Canonical file: `tests/golden/golden_cases.json` in this repo (D8). Seed it from Appendix B. Every case gets
  `mathjson_rows` (canonical MathJSON from the Part 30 doc; the doc's example table and the test inputs are the
  same artefact), `feature`, `op`, `expected` (computed independently of the engine, in SymPy), `compare`,
  `expect_status`. Extend the generator script accordingly. Check that the expected values really come from an
  independent SymPy run, not from the engine.
- `tests/golden/` parametrised from the JSON; skips cases whose feature flag is false; implements every compare
  mode: `equivalent`, `solution_set`, `relational`, `solution_map`, `antiderivative` (differentiate, compare to the
  integrand, ignore `+C`), `matrix`, `ode_*` (arbitrary constant name), `status_only`.
- Helper converting a payload to a SymPy object via `result_ascii` (Part 31).
- CI matrix: Python 3.12/3.13/3.14, ruff + mypy kept green, schema-drift check (Part 29), capability-honesty check.
- The file's semantic notes (`-3^2 = -9`, mixed number `2 1/3 = 2+1/3`, `{}_5C_2` = nCr, `{}_5P_2` = nPr) are
  decisions: change a case only deliberately and record why. Resolve D2 here (default: one-sided infinite limit =
  `exact` `oo`/`-oo`) and make `limit_02/03` match.
- Add the B13 regression cases (Part 34) as permanent golden entries.

## Capability honesty
Flags flip to true only in the same change that makes every golden case of that feature pass. The harness reports a
per-feature table (passing/failing/skipped) as a CI artefact.

## Acceptance
Golden suite runs in CI with `solve_json`; `capabilities()` is enforced by the suite; the report is attached to
every tagged release.
