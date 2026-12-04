# Changes vs the baseline run

Baseline: **original benchmark run: SymPy 1.14.0, SmartSolver 0.4.1 @ f0d46a1, StepSolver 0.1.0 @ bd8ea4f (2026-10-23, 1-core sandbox)**.

| Engine | Baseline version | This run | Baseline overall | This overall | Delta |
|---|---|---|---|---|---|
| SymPy (direct) | 1.14.0  | 1.14.0  | 75.5 | 75.3 | -0.2 |
| StepSolver | 0.1.0 bd8ea4ff | 0.2.0 b895acc+ | 87.4 | 97.2 | 9.8 |

| Component | SymPy (direct) (base -> now) | StepSolver (base -> now) |
|---|---|---|
| correctness | 91.7 -> 91.7 | 93.1 -> 98.6 |
| derivations | 43.3 -> 43.3 | 80.3 -> 93.9 |
| coverage | 98.6 -> 98.6 | 95.8 -> 100.0 |
| reliability | 64.3 -> 64.3 | 90.2 -> 98.0 |
| integration | 85.7 -> 85.7 | 78.6 -> 92.9 |
| performance | 92.3 -> 88.0 | 64.8 -> 100.0 |

## Regressions (strictly correct before, not now): 0

None.

## Improvements (not strictly correct before, correct now): 4

| Engine | Case | Before | Now |
|---|---|---|---|
| StepSolver | C07 | invalid_answer | valid |
| StepSolver | C10 | unsupported | valid |
| StepSolver | K02 | invalid_answer | valid |
| StepSolver | K03 | unsupported | valid |

## Other status changes: 1

| Engine | Case | Before | Now |
|---|---|---|---|
| StepSolver | G04 | unsupported | invalid_answer |

*Derivation scores that relied on the earlier manual overlay fall back to automated scores when output changed; compare derivation means with that in mind.*

