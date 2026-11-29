# Overlay for Part 11 — `app-integration` branch only

Apply this **in addition to** `main-branch/11_inequalities.md`. Math capability described here is generic: implement it on a
branch cut from `main`, merge to `main`, then merge `main` into `app-integration`. The contract pieces (MathJSON heads,
golden cases, capability flags) are committed on `app-integration` only. See `00_BRANCH_SETUP.md`.

## App-integration requirements (F12, B13)
`2x+3>7` must produce `x > 2` (the probe returned "No solution"); confirm MathJSON inference routes relations to
`solve_inequality`. Cover `>= <= <`, compound and absolute-value inequalities, interval notation output, sign-flip
step on negative multiplication. Golden `inequality_01` (compare mode `relational`); flag `inequality`.
