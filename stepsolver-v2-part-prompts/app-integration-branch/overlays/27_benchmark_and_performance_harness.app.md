# Overlay for Part 27 — `app-integration` branch only

Apply this **in addition to** `main-branch/27_benchmark_and_performance_harness.md`. Math capability described here is generic: implement it on a
branch cut from `main`, merge to `main`, then merge `main` into `app-integration`. The contract pieces (MathJSON heads,
golden cases, capability flags) are committed on `app-integration` only. See `00_BRANCH_SETUP.md`.

## Relationship to the golden suite
The golden suite (Part 33) is the **acceptance** set for the app integration. This harness extends it with wider
categories, performance and memory reporting. Reuse the golden JSON loader; do not duplicate cases.
