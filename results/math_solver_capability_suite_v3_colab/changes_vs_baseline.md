# Changes vs the baseline run

Baseline: **V3 capability-suite baseline: StepSolver 0.1.0 (Jayfraggs/stepsolver main @ 890302b6) and SymPy 1.14.0, measured in a sandbox BEFORE the V2 features existed. Case-level statuses only (no scores/timings), so 'changes vs baseline' lists per-case regressions and improvements.**.

| Engine | Baseline version | This run | Baseline overall | This overall | Delta |
|---|---|---|---|---|---|
| SymPy (direct) | 1.14.0  | 1.14.0  | n/a | 73.2 | n/a |
| StepSolver | 0.1.0 890302b6 | 0.1.0 V2-imple | n/a | 77.8 | n/a |

| Component | SymPy (direct) (base -> now) | StepSolver (base -> now) |
|---|---|---|
| correctness | n/a -> 89.1 | n/a -> 67.6 |
| derivations | n/a -> 44.8 | n/a -> 87.5 |
| coverage | n/a -> 92.7 | n/a -> 68.9 |
| honesty | n/a -> 60.5 | n/a -> 86.0 |
| reliability | n/a -> 69.3 | n/a -> 97.4 |
| integration | n/a -> 78.6 | n/a -> 85.7 |
| performance | n/a -> 79.0 | n/a -> 61.2 |

## Regressions (strictly correct before, not now): 0

None.

## Improvements (not strictly correct before, correct now): 51

| Engine | Case | Before | Now |
|---|---|---|---|
| StepSolver | TR01 | runtime_error | valid |
| StepSolver | TR02 | runtime_error | valid |
| StepSolver | TR03 | runtime_error | valid |
| StepSolver | TR06 | runtime_error | valid |
| StepSolver | TR07 | runtime_error | valid |
| StepSolver | TR08 | runtime_error | valid |
| StepSolver | TR09 | runtime_error | valid |
| StepSolver | TR26 | runtime_error | valid |
| StepSolver | TR27 | runtime_error | valid |
| StepSolver | TR28 | runtime_error | valid |
| StepSolver | TR29 | runtime_error | valid |
| StepSolver | TR33 | runtime_error | valid |
| StepSolver | TR34 | runtime_error | valid |
| StepSolver | TR35 | runtime_error | valid |
| StepSolver | MX01 | unsupported | valid |
| StepSolver | MX02 | unsupported | valid |
| StepSolver | MX03 | unsupported | valid |
| StepSolver | MX04 | unsupported | valid |
| StepSolver | MX05 | unsupported | valid |
| StepSolver | MX06 | unsupported | valid |
| StepSolver | MX07 | unsupported | valid |
| StepSolver | MX08 | unsupported | valid |
| StepSolver | MX09 | runtime_error | valid |
| StepSolver | MX10 | runtime_error | valid |
| StepSolver | MX11 | runtime_error | valid |
| StepSolver | MX12 | unsupported | valid |
| StepSolver | MX13 | unsupported | valid |
| StepSolver | MX14 | unsupported | valid |
| StepSolver | MX15 | unsupported | valid |
| StepSolver | MX16 | unsupported | valid |
| StepSolver | MX17 | unsupported | valid |
| StepSolver | MX18 | runtime_error | valid |
| StepSolver | MX19 | runtime_error | valid |
| StepSolver | MX20 | runtime_error | valid |
| StepSolver | MX21 | runtime_error | valid |
| StepSolver | SQ32 | runtime_error | valid |
| StepSolver | DV01 | runtime_error | valid |
| StepSolver | DV02 | runtime_error | valid |
| StepSolver | DV05 | runtime_error | valid |
| StepSolver | DV06 | runtime_error | valid |
| StepSolver | DV07 | runtime_error | valid |
| StepSolver | DV08 | runtime_error | valid |
| StepSolver | DV09 | runtime_error | valid |
| StepSolver | DV12 | runtime_error | valid |
| StepSolver | LM22 | runtime_error | valid |
| StepSolver | LM23 | runtime_error | valid |
| StepSolver | LM24 | runtime_error | valid |
| StepSolver | IN13 | runtime_error | valid |
| StepSolver | IN14 | runtime_error | valid |
| StepSolver | IN15 | runtime_error | valid |
| StepSolver | IN27 | runtime_error | valid |

## Other status changes: 16

| Engine | Case | Before | Now |
|---|---|---|---|
| StepSolver | TR04 | runtime_error | invalid_answer |
| StepSolver | TR05 | runtime_error | invalid_answer |
| StepSolver | TR17 | runtime_error | invalid_answer |
| StepSolver | TR18 | runtime_error | invalid_answer |
| StepSolver | TR19 | runtime_error | invalid_answer |
| StepSolver | TR21 | runtime_error | invalid_answer |
| StepSolver | TR22 | runtime_error | invalid_answer |
| StepSolver | TR23 | runtime_error | invalid_answer |
| StepSolver | TR24 | runtime_error | invalid_answer |
| StepSolver | TR25 | runtime_error | invalid_answer |
| StepSolver | IN01 | runtime_error | unsupported |
| StepSolver | DM04 | runtime_error | unsupported |
| StepSolver | DM05 | runtime_error | unsupported |
| StepSolver | DM06 | runtime_error | unsupported |
| StepSolver | DM08 | runtime_error | invalid_answer |
| StepSolver | DM11 | runtime_error | invalid_answer |

*Derivation scores that relied on the earlier manual overlay fall back to automated scores when output changed; compare derivation means with that in mind.*

