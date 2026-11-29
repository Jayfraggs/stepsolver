# StepSolver: Coverage, Correctness, and Performance Improvement Prompts

This archive contains five sequential prompts for a coding agent working on a fork of `DavideGalilei/stepsolver`.

## Recommended order

1. `01_fork_baseline_and_map.md` — fork/branch safely, inspect the current checkout, reproduce the baseline, and identify the exact code paths.
2. `02_identity_equations_and_reciprocal_integrals.md` — fix C10 and G04 with domain-aware results and regression tests.
3. `03_numeric_root_finding_and_k03.md` — provide a typed numerical-solving API, Newton-method workings, and deterministic handling of K03/K04.
4. `04_performance_parser_and_optional_web_deps.md` — optimize measured hot paths, add native `ln` support, reduce adapter overrides, and move web-only dependencies to an extra.
5. `05_full_regression_benchmark_and_commit.md` — run checks, regenerate benchmark results honestly, review the diff, commit, and push only to the fork when possible.

Run one prompt at a time, in order, in the **same agent session and working tree**. Each stage depends on the earlier stage's findings. The agent must read the repository's `AGENTS.md` (if present), README, test conventions, and current Git state before editing.

## Evidence and baseline caveats

The uploaded `math_solver_benchmark_results.zip` was inspected while preparing these prompts. Its summary records a 72-case benchmark on StepSolver commit `25b6f49c5db54873c3f94fdd4075bf2b86c76fb` and reports C10, K03, and G04 as the three declined StepSolver cases. It contains `results/scores.json`, not `scores_2.json`; it reports approximately 407.9 ms warm median for `integrate` and a 412.2 ms warm p95 across common cases. These are **baseline observations for that recorded environment/commit**, not guarantees for the current checkout or another machine. Re-check the exact local files, branch, versions, and measured results before making claims.

The reported 72/72 target is conditional: it is achieved only if the unchanged 72-case benchmark judges every result strictly correct and in the required form. Do not edit expected answers, tolerances, scoring rules, or adapter accounting merely to improve scores. The benchmark notes a K04 specification typo: the real root of `x^5 - x - 1` is about `1.1673039782614187`; the printed `1.167304015` is not the value to hard-code.

## Non-negotiable engineering rules

- Preserve the typed AST, result model, and public API conventions unless a small, documented extension is necessary.
- A fast verification path may prove equivalence quickly, but must never treat an inconclusive check as proof. Fall back to a stronger check.
- Preserve the original expression's domain. Rational simplification, cancellation, integration, and identity solving must not silently add points where the input was undefined.
- Use numeric results as numeric results; do not mislabel an approximation as an exact symbolic answer.
- Unknown functions must never be silently accepted as verified mathematics. `ln` is a deliberate alias for the natural logarithm, not a blanket relaxation of the function allow-list.
- Do not assert performance wins from a single run. Compare repeated warm measurements in the same environment and retain correctness/derivation tests.
- Do not push to the upstream repository. Push only to the user's fork (`origin`) and only when authenticated and the target remote is confirmed.
