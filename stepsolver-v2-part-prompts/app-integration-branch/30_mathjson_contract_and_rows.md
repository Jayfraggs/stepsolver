# Part 30 — MathJSON contract, multi-row problems, operation inference (B5, B6, B11 encoding)

**Branch:** `app-integration` only (see `00_BRANCH_SETUP.md`).

**Goal:** a written, tested contract for how every keypad template reaches the engine as MathJSON, and how rows
become one problem. **Depends on:** 02, 29. **Reference:** work list B5, B6, B11, Appendix A, D3–D6, D10.

## `problem_from_rows(rows)` (B5)
- 1 row -> `query_from_mathjson`. >=2 rows, all `Equal` -> wrapped as `["List", ...]` and solved as a system.
- **Definition rows** (`Equal(f(args), body)` where `f` is not a built-in) are substituted into the final
  expression; reject shadowing of built-ins and recursion/cycles. Any other mix -> `invalid_input` naming the row index.
- Inequalities inside a system -> `status: unsolved`, `reason_code: unsupported_system_inequality`.
- `options.variable` overrides variable inference; implement D4 (`2+2=4` -> truth check) and D5 (multi-unknown policy).
- MathLive's `Error` head maps to `invalid_input` with the row.
- Tests: golden `system_01` and `function_def_01`, plus negatives (empty row, mixed rows, definition cycle).

## `docs/mathjson-contract.md` (B6) — written in two passes
- **Pass 1 now:** the inference table (`Integrate`/`D`/`Derivative`/`Limit`/`Sum`/`Product`/`nsolve` -> that
  operation; list of `Equal` -> system; `Equal` -> solve; other relation -> inequality; list-of-lists -> matrix;
  else simplify/evaluate), **one canonical MathJSON per keypad template** (Appendix A, ~40 templates), and the
  supported-head table. Heads to add where features are in scope: `Determinant`, `Inverse`, `Transpose`,
  `Conjugate`, `Sign`, the trig families, combinatorics (`Choose`, permutation/combination forms), degree/DMS markers.
- Unknown head -> structured result naming the head (`unsolved` + `unsupported_function`, Part 02 mapping).
- Angle/degree marker encoding (B11/D6) and the `e` = Euler's constant rule (D3) stated explicitly.
- **Pass 2 later**, when the owner supplies the list of heads MathLive really emits (an app-side spike). Rule per
  mismatch: *semantic* difference -> the engine; *pure reshaping* (e.g. a `Matrix` wrapper -> list of lists) -> the
  app's adapter. Do not guess MathLive's output; ask for the spike results.
- D10: document each undefined key (`□V□`, list, sequence, `rad`, percent, mixed numbers) as defined or as a
  permanent stub (flag stays false).

## Tests
A test feeds **every canonical form** in the doc through `query_from_mathjson` and checks operation + result, so
the doc cannot drift. The doc's example table and the golden `mathjson_rows` are the same artefact (Part 33).

## Acceptance
Pass-1 doc complete and tested; `problem_from_rows` implemented; negative cases return structured errors.
