# Overlay for Part 10 — `app-integration` branch only

Apply this **in addition to** `main-branch/10_equations_and_solution_sets.md`. Math capability described here is generic: implement it on a
branch cut from `main`, merge to `main`, then merge `main` into `app-integration`. The contract pieces (MathJSON heads,
golden cases, capability flags) are committed on `app-integration` only. See `00_BRANCH_SETUP.md`.

## App-integration requirements (D4, D5, B5)
- An equation with no variable (`2+2=4`) returns a truth check (`True`/`False`, `result_kind = relation`), not an error (D4).
- Single equation with several unknowns (`x+y=5`): honour `options.variable`; otherwise the documented D5 policy;
  add golden cases.
- Inequalities inside a system -> `unsolved` + `reason_code: unsupported_system_inequality`.
- Golden `equation_01`, `equation_02`, `system_01`; flags `equation`, `system`.
