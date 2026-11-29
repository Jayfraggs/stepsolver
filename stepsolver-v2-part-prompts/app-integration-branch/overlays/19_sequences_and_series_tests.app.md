# Overlay for Part 19 — `app-integration` branch only

Apply this **in addition to** `main-branch/19_sequences_and_series_tests.md`. Math capability described here is generic: implement it on a
branch cut from `main`, merge to `main`, then merge `main` into `app-integration`. The contract pieces (MathJSON heads,
golden cases, capability flags) are committed on `app-integration` only. See `00_BRANCH_SETUP.md`.

## App-integration requirements (F15)
Finite numeric and symbolic-bound sums and products with steps; infinite series report a value or `divergent`;
exceeding the 10 000-term cap is `limit_exceeded`, not a wrong answer. Golden `sum_01`, `sum_02`; flag `sum`.
