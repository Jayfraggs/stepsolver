# Part 31 — Error mapping, JSON entry points, limits, warmup, memory, result fields (B7, B8, B12)

**Branch:** `app-integration` only (see `00_BRANCH_SETUP.md`).

**Goal:** a worker-safe, never-raising JSON API with honest escalation signals. **Depends on:** 02, 29, 30.
**Reference:** work list B7, B8, B12, D9.

## B7 — Error taxonomy and escalation signal
Implement the Part 02 mapping table end to end (add `UnsupportedError(QueryError)`, additive `reason_code`).
Check what currently falls into `IsolatedErrorCode.solver_failed` and map it correctly. One test per table row, and
a test that **no exception escapes** `solve_json`/`preview_json` (include garbage JSON, huge/deep input, cyclic
definitions, NaN/Infinity). Only `unsolved` is escalatable; `invalid_input` and `limit_exceeded` never are.

## B8 — Worker-safe JSON API
- `solve_json(request: dict) -> dict` and `preview_json(...)`. Request: `{rows: [MathJSON...], options: {domain?,
  variable?, angle_mode?: "rad"}}`. Pipeline: parse request -> `problem_from_rows` -> **new public
  `validate_query(query, limits)`** wrapping the private AST/finite-range/matrix validators -> `Solver().solve` ->
  `solve_payload` -> bounded trimming (64 steps, 8192-char fields via `bounded_solution`; a `ValidatedSolveRequest`
  can be built after validation) -> dict including `schema_version`. Never raises.
- MathJSON limits: measure real MathJSON sizes for the keypad templates (D9); measure `request_bytes` after
  normalisation or raise it with evidence; expose via `capabilities().limits`. Oversized or too-deep MathJSON is
  rejected as `limit_exceeded` (it must not bypass the ASCII-era limits).
- `warmup()` imports all lazy SymPy paths and runs a few tiny solves (solve, diff, integrate); record cold first
  request vs warm.
- `scripts/mem_check.py`: golden set x50 in one process, RSS logged; document the growth number; if it grows add a
  SymPy cache-clear hook and a recommendation to recycle workers after N jobs.
- Document: not thread-safe (one request at a time per process); no `signal.alarm`; entry points picklable and
  spawn-safe.

## B12 — Clean result value
- Additive `result_ascii: str` on solve and preview payloads: value only, engine ASCII syntax, round-trippable
  through `parse_expression`; documented fallback when `result_latex` is null.
- Optional `result_kind`: `scalar | solution_set | relation | matrix | sequence | none`.
- In the schema (Part 29); changelog entry (additive, no `SCHEMA_VERSION` bump).

## Acceptance
Golden set passes through `solve_json`; oversized input rejected; memory and warmup numbers documented in
`docs/workers.md` and the changelog.
