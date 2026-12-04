# Changes vs the baseline run

Baseline: **V3 capability-suite baseline: StepSolver 0.1.0 (Jayfraggs/stepsolver main @ 890302b6) and SymPy 1.14.0, measured in a sandbox BEFORE the V2 features existed. Case-level statuses only (no scores/timings), so 'changes vs baseline' lists per-case regressions and improvements.**.

| Engine | Baseline version | This run | Baseline overall | This overall | Delta |
|---|---|---|---|---|---|
| SymPy (direct) | 1.14.0  | 1.14.0  | n/a | 73.1 | n/a |
| StepSolver | 0.1.0 890302b6 | 0.2.0 b895acc+ | n/a | 97.9 | n/a |

| Component | SymPy (direct) (base -> now) | StepSolver (base -> now) |
|---|---|---|
| correctness | n/a -> 89.1 | n/a -> 98.9 |
| derivations | n/a -> 44.4 | n/a -> 95.0 |
| coverage | n/a -> 92.7 | n/a -> 98.6 |
| honesty | n/a -> 60.5 | n/a -> 100.0 |
| reliability | n/a -> 69.2 | n/a -> 99.0 |
| integration | n/a -> 78.6 | n/a -> 92.9 |
| performance | n/a -> 79.0 | n/a -> 100.0 |

## Regressions (strictly correct before, not now): 1

| Engine | Case | Before | Now | Detail |
|---|---|---|---|---|
| SymPy (direct) | IN03 | valid | invalid_answer | domain_error |

## Improvements (not strictly correct before, correct now): 182

| Engine | Case | Before | Now |
|---|---|---|---|
| SymPy (direct) | IN12 | invalid_answer | valid |
| StepSolver | TR01 | runtime_error | valid |
| StepSolver | TR02 | runtime_error | valid |
| StepSolver | TR03 | runtime_error | valid |
| StepSolver | TR04 | runtime_error | valid |
| StepSolver | TR05 | runtime_error | valid |
| StepSolver | TR06 | runtime_error | valid |
| StepSolver | TR07 | runtime_error | valid |
| StepSolver | TR08 | runtime_error | valid |
| StepSolver | TR09 | runtime_error | valid |
| StepSolver | TR10 | invalid_answer | valid |
| StepSolver | TR13 | invalid_answer | valid |
| StepSolver | TR14 | invalid_answer | valid |
| StepSolver | TR15 | invalid_answer | valid |
| StepSolver | TR16 | invalid_answer | valid |
| StepSolver | TR17 | runtime_error | valid |
| StepSolver | TR18 | runtime_error | valid |
| StepSolver | TR19 | runtime_error | valid |
| StepSolver | TR26 | runtime_error | valid |
| StepSolver | TR27 | runtime_error | valid |
| StepSolver | TR28 | runtime_error | valid |
| StepSolver | TR29 | runtime_error | valid |
| StepSolver | TR33 | runtime_error | valid |
| StepSolver | TR34 | runtime_error | valid |
| StepSolver | TR35 | runtime_error | valid |
| StepSolver | AN01 | runtime_error | valid |
| StepSolver | AN02 | runtime_error | valid |
| StepSolver | AN03 | runtime_error | valid |
| StepSolver | AN04 | runtime_error | valid |
| StepSolver | AN05 | runtime_error | valid |
| StepSolver | AN06 | runtime_error | valid |
| StepSolver | AN07 | runtime_error | valid |
| StepSolver | AN08 | runtime_error | valid |
| StepSolver | AN09 | runtime_error | valid |
| StepSolver | AN10 | runtime_error | valid |
| StepSolver | AN11 | runtime_error | valid |
| StepSolver | AN12 | runtime_error | valid |
| StepSolver | AN13 | runtime_error | valid |
| StepSolver | CX07 | runtime_error | valid |
| StepSolver | CX08 | runtime_error | valid |
| StepSolver | CX09 | runtime_error | valid |
| StepSolver | CX16 | runtime_error | valid |
| StepSolver | CX17 | runtime_error | valid |
| StepSolver | CX18 | runtime_error | valid |
| StepSolver | SG01 | runtime_error | valid |
| StepSolver | SG02 | runtime_error | valid |
| StepSolver | SG03 | runtime_error | valid |
| StepSolver | SG04 | runtime_error | valid |
| StepSolver | SG05 | runtime_error | valid |
| StepSolver | SG06 | runtime_error | valid |
| StepSolver | SG07 | runtime_error | valid |
| StepSolver | SG08 | runtime_error | valid |
| StepSolver | SG13 | runtime_error | valid |
| StepSolver | SG15 | runtime_error | valid |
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
| StepSolver | CB01 | runtime_error | valid |
| StepSolver | CB02 | runtime_error | valid |
| StepSolver | CB03 | runtime_error | valid |
| StepSolver | CB06 | runtime_error | valid |
| StepSolver | CB07 | runtime_error | valid |
| StepSolver | CB08 | runtime_error | valid |
| StepSolver | CB09 | runtime_error | valid |
| StepSolver | CB11 | runtime_error | valid |
| StepSolver | CB12 | runtime_error | valid |
| StepSolver | CB14 | runtime_error | valid |
| StepSolver | CB15 | runtime_error | valid |
| StepSolver | CB18 | runtime_error | valid |
| StepSolver | CB19 | runtime_error | valid |
| StepSolver | FN01 | input_incompatible | valid |
| StepSolver | FN02 | input_incompatible | valid |
| StepSolver | FN03 | input_incompatible | valid |
| StepSolver | FN04 | input_incompatible | valid |
| StepSolver | FN05 | input_incompatible | valid |
| StepSolver | FN06 | input_incompatible | valid |
| StepSolver | FN07 | input_incompatible | valid |
| StepSolver | FN08 | input_incompatible | valid |
| StepSolver | FN09 | input_incompatible | valid |
| StepSolver | FN10 | input_incompatible | valid |
| StepSolver | FN11 | input_incompatible | valid |
| StepSolver | FN12 | input_incompatible | valid |
| StepSolver | FN13 | input_incompatible | valid |
| StepSolver | FN14 | input_incompatible | valid |
| StepSolver | FN15 | input_incompatible | valid |
| StepSolver | FN16 | input_incompatible | valid |
| StepSolver | PC01 | input_incompatible | valid |
| StepSolver | PC02 | input_incompatible | valid |
| StepSolver | PC03 | input_incompatible | valid |
| StepSolver | PC04 | input_incompatible | valid |
| StepSolver | PC05 | input_incompatible | valid |
| StepSolver | PC06 | input_incompatible | valid |
| StepSolver | PC07 | input_incompatible | valid |
| StepSolver | PC08 | input_incompatible | valid |
| StepSolver | PC09 | input_incompatible | valid |
| StepSolver | PC10 | input_incompatible | valid |
| StepSolver | PC11 | input_incompatible | valid |
| StepSolver | PC12 | input_incompatible | valid |
| StepSolver | PC13 | input_incompatible | valid |
| StepSolver | PC14 | input_incompatible | valid |
| StepSolver | PC15 | input_incompatible | valid |
| StepSolver | PC16 | input_incompatible | valid |
| StepSolver | OD01 | input_incompatible | valid |
| StepSolver | OD02 | input_incompatible | valid |
| StepSolver | OD03 | input_incompatible | valid |
| StepSolver | OD04 | input_incompatible | valid |
| StepSolver | OD05 | input_incompatible | valid |
| StepSolver | OD06 | input_incompatible | valid |
| StepSolver | OD08 | input_incompatible | valid |
| StepSolver | OD09 | input_incompatible | valid |
| StepSolver | OD10 | input_incompatible | valid |
| StepSolver | OD11 | input_incompatible | valid |
| StepSolver | OD12 | input_incompatible | valid |
| StepSolver | OD14 | input_incompatible | valid |
| StepSolver | OD15 | input_incompatible | valid |
| StepSolver | OD16 | input_incompatible | valid |
| StepSolver | SQ19 | unsupported | valid |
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
| StepSolver | IN01 | runtime_error | valid |
| StepSolver | IN03 | invalid_answer | valid |
| StepSolver | IN08 | invalid_answer | valid |
| StepSolver | IN12 | unsupported | valid |
| StepSolver | IN13 | runtime_error | valid |
| StepSolver | IN14 | runtime_error | valid |
| StepSolver | IN15 | runtime_error | valid |
| StepSolver | IN17 | invalid_answer | valid |
| StepSolver | IN25 | invalid_answer | valid |
| StepSolver | IN27 | runtime_error | valid |
| StepSolver | DM03 | unsupported | valid |
| StepSolver | DM04 | runtime_error | valid |
| StepSolver | DM05 | runtime_error | valid |
| StepSolver | DM06 | runtime_error | valid |
| StepSolver | DM07 | invalid_answer | valid |
| StepSolver | DM08 | runtime_error | valid |
| StepSolver | DM09 | invalid_answer | valid |
| StepSolver | DM10 | invalid_answer | valid |
| StepSolver | DM11 | runtime_error | valid |
| StepSolver | DM12 | invalid_answer | valid |
| StepSolver | DM13 | unsupported | valid |
| StepSolver | DM15 | runtime_error | valid |
| StepSolver | DM16 | runtime_error | valid |
| StepSolver | DM17 | runtime_error | valid |
| StepSolver | DM18 | runtime_error | valid |
| StepSolver | DM19 | runtime_error | valid |
| StepSolver | DM20 | runtime_error | valid |
| StepSolver | DM21 | runtime_error | valid |
| StepSolver | DM22 | runtime_error | valid |
| StepSolver | DM23 | runtime_error | valid |
| StepSolver | DM24 | runtime_error | valid |
| StepSolver | DM25 | runtime_error | valid |
| StepSolver | DM26 | runtime_error | valid |
| StepSolver | DM27 | runtime_error | valid |
| StepSolver | DM28 | runtime_error | valid |

## Other status changes: 5

| Engine | Case | Before | Now |
|---|---|---|---|
| StepSolver | TR21 | runtime_error | invalid_answer |
| StepSolver | TR22 | runtime_error | invalid_answer |
| StepSolver | TR23 | runtime_error | invalid_answer |
| StepSolver | TR24 | runtime_error | invalid_answer |
| StepSolver | TR25 | runtime_error | invalid_answer |

*Derivation scores that relied on the earlier manual overlay fall back to automated scores when output changed; compare derivation means with that in mind.*

