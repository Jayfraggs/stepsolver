# Changes vs the baseline run

Baseline: **original hard-suite run: SymPy 1.14.0, SmartSolver 0.4.1 @ f0d46a1, StepSolver 0.1.0 @ bd8ea4f (2026-10-26, 1-core sandbox)**.

| Engine | Baseline version | This run | Baseline overall | This overall | Delta |
|---|---|---|---|---|---|
| SymPy (direct) | 1.14.0  | 1.14.0  | 78.2 | 77.9 | -0.3 |
| StepSolver | 0.1.0 bd8ea4ff | 0.2.0 b895acc+ | 81.7 | 98.5 | 16.8 |

| Component | SymPy (direct) (base -> now) | StepSolver (base -> now) |
|---|---|---|
| correctness | 93.4 -> 93.4 | 88.7 -> 100.0 |
| derivations | 40.0 -> 40.0 | 59.2 -> 95.2 |
| coverage | 97.8 -> 97.8 | 91.0 -> 100.0 |
| honesty | 100.0 -> 100.0 | 100.0 -> 100.0 |
| reliability | 66.5 -> 66.5 | 89.4 -> 99.0 |
| integration | 85.7 -> 85.7 | 78.6 -> 92.9 |
| performance | 83.3 -> 74.4 | 55.6 -> 100.0 |

## Regressions (strictly correct before, not now): 0

None.

## Improvements (not strictly correct before, correct now): 9

| Engine | Case | Before | Now |
|---|---|---|---|
| StepSolver | M04 | invalid_answer | valid |
| StepSolver | M08 | invalid_answer | valid |
| StepSolver | N10 | invalid_answer | valid |
| StepSolver | R06 | unsupported | valid |
| StepSolver | R07 | unsupported | valid |
| StepSolver | R09 | unsupported | valid |
| StepSolver | R13 | unsupported | valid |
| StepSolver | R14 | unsupported | valid |
| StepSolver | R15 | unsupported | valid |

## Other status changes: 0

None.

*Derivation scores that relied on the earlier manual overlay fall back to automated scores when output changed; compare derivation means with that in mind.*

