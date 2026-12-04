# Changes vs the baseline run

Baseline: **original benchmark run: SymPy 1.14.0, SmartSolver 0.4.1 @ f0d46a1, StepSolver 0.1.0 @ bd8ea4f (2026-10-23, 1-core sandbox)**.

| Engine | Baseline version | This run | Baseline overall | This overall | Delta |
|---|---|---|---|---|---|
| SymPy (direct) | 1.14.0  | 1.14.0  | 75.5 | 75.1 | -0.4 |
| StepSolver | 0.1.0 bd8ea4ff | 0.2.0 b895acc+ | 87.4 | 98.1 | 10.7 |

| Component | SymPy (direct) (base -> now) | StepSolver (base -> now) |
|---|---|---|
| correctness | 91.7 -> 90.8 | 93.1 -> 100.0 |
| derivations | 43.3 -> 43.8 | 80.3 -> 95.0 |
| coverage | 98.6 -> 98.6 | 95.8 -> 100.0 |
| reliability | 64.3 -> 64.5 | 90.2 -> 99.0 |
| integration | 85.7 -> 85.7 | 78.6 -> 92.9 |
| performance | 92.3 -> 86.1 | 64.8 -> 100.0 |

## Regressions (strictly correct before, not now): 0

None.

## Improvements (not strictly correct before, correct now): 5

| Engine | Case | Before | Now |
|---|---|---|---|
| StepSolver | C07 | invalid_answer | valid |
| StepSolver | C10 | unsupported | valid |
| StepSolver | G04 | unsupported | valid |
| StepSolver | K02 | invalid_answer | valid |
| StepSolver | K03 | unsupported | valid |

## Other status changes: 0

None.

*Derivation scores that relied on the earlier manual overlay fall back to automated scores when output changed; compare derivation means with that in mind.*

