# Failure analysis (generated from this run's data)

Reproduce any row after setup: `envs/judge/bin/python bench/runner.py --solver <name> --case <ID> --no-timing --out /tmp/x`, then inspect `/tmp/x/<name>.json` (raw reply: `api_call`, `input_sent`, `raw_output`, `steps`, traceback tail). Verdicts: `results/raw_results.json` (`status`, `status_detail`, `judge_detail`).

## 1. Incorrect answers (and values correct but not strictly correct)

| Case | Engine | Input | Expected (spec) | Actual | Call | Verdict |
|---|---|---|---|---|---|---|
| M04 | SymPy (direct) | `Simplify (x^3 - 8)/(x^2 - 4)` | (x^2 + 2x + 4)/(x + 2), x != 2, x != -2 | `(x**3 - 8)/(x**2 - 4)` | `sympy.simplify(parse(expr))` | invalid_answer |
| M05 | SymPy (direct) | `Simplify (1/x + 1/y)/(1/x - 1/y)` | (x + y)/(y - x), x != 0, y != 0 | `(-x - y)/(x - y)` | `sympy.simplify(parse(expr))` | valid |
| M08 | SymPy (direct) | `Simplify sqrt(7 + 4*sqrt(3))` | 2 + sqrt(3) | `sqrt(4*sqrt(3) + 7)` | `sympy.simplify(parse(expr))` | invalid_answer |
| N05 | SymPy (direct) | `log(x) + log(x - 3) = log(4)` | x = 4 (x = -1 outside the domain) | `{-1, 4}` | `sympy.solveset(Eq(lhs, rhs), x, Reals)` | wrong_solution_set |
| R06 | SymPy (direct) | `Integrate 1/(x^2 - 1)` | (1/2) ln/(x-1)/(x+1)/ + C on each interv | `log(x - 1)/2 - log(x + 1)/2` | `sympy.integrate(expr, x)` | domain_error |

Rows with status `valid` but not strictly correct have the right value and miss a declared domain-reporting or form requirement.

## 2. Missing or invalid intermediate steps

- **SymPy (direct)** opaque/structural-only derivations (0): none
  - answered but no derivation at all (74): M01, M02, M03, M04, M05, M06, M07, M08, N01, N02, N03, N04, N05, N06, N07, N08, N09, N10, N11, O01, O02, O03, O04, O05, O06, O07, O08, P01, P02, P03, P04, P05, Q01, Q02, Q03, Q04, Q05, S01, S02, S03 ...
- **StepSolver** opaque/structural-only derivations (0): none
  - answered but no derivation at all (0): none

**Automatically detected invalid/misrendered steps** (consecutive-step equivalence check; a displayed step that is not equivalent to the one before it):

None detected.

**Derivations replaced by a direct-evaluation override (steps do not produce the answer):** none.
**Workings from a code path separate from the answer:** SymPy (direct) R01, SymPy (direct) R02, SymPy (direct) R03, SymPy (direct) R04, SymPy (direct) R05, SymPy (direct) R06, SymPy (direct) R07, SymPy (direct) R08, SymPy (direct) R09, SymPy (direct) R10, SymPy (direct) R11, SymPy (direct) R12, SymPy (direct) R13, SymPy (direct) R14, SymPy (direct) R15.

## 3. Domain and extraneous-solution errors

| Case | Engine | Input | Expected (spec) | Actual | Call | Verdict |
|---|---|---|---|---|---|---|
| M04 | SymPy (direct) | `Simplify (x^3 - 8)/(x^2 - 4)` | (x^2 + 2x + 4)/(x + 2), x != 2, x != -2 | `(x**3 - 8)/(x**2 - 4)` | `sympy.simplify(parse(expr))` | invalid_answer |
| M05 | SymPy (direct) | `Simplify (1/x + 1/y)/(1/x - 1/y)` | (x + y)/(y - x), x != 0, y != 0 | `(-x - y)/(x - y)` | `sympy.simplify(parse(expr))` | valid |
| R06 | SymPy (direct) | `Integrate 1/(x^2 - 1)` | (1/2) ln/(x-1)/(x+1)/ + C on each interv | `log(x - 1)/2 - log(x + 1)/2` | `sympy.integrate(expr, x)` | domain_error |

## 4. Unsupported operations

- **SymPy (direct)** no API: none
  - declared unsolved by the engine: none
- **StepSolver** no API: none
  - declared unsolved by the engine: none

## 5. Parsing / input-format incompatibilities

Input-incompatible results (engine rejected the adapted syntax): none.

Cases that needed a documented adapter override/normalisation/composition: none.


## 6. Runtime and dependency failures

- No runtime errors, timeouts or infrastructure failures in the main pass.
- **SymPy (direct) / heavy_equation**: worker timeout after 15s - external kill needed
- **SymPy (direct) / untrusted_input_canary**: INPUT EVALUATED AS PYTHON (math.factorial(4)=24 reached the solver): "24"

## 7. Cases the evaluator cannot judge reliably (manual-review flags)

| Engine | Case | Reason |
|---|---|---|
| SymPy (direct) | M04 | restriction-reporting decided by text matching |
| SymPy (direct) | M05 | restriction-reporting decided by text matching |
| SymPy (direct) | S06 | correct negative result signalled by an error: ValueError: The limit does not exist since left hand limit = -1 and right hand limit = 1 |
| SymPy (direct) | S07 | DNE accepted via AccumBounds/nan (engine signals oscillation/undefined) |
| SymPy (direct) | T06 | correct negative result signalled by an error: NonInvertibleMatrixError: Matrix det == 0; not invertible. |
| StepSolver | M04 | restriction-reporting decided by text matching |
| StepSolver | M05 | restriction-reporting decided by text matching |

- Restriction reporting is decided by text matching of reported constraints.
- K03/K04 use the closest documented API; K04's reference differs from the specification's printed digits (specification typo).
- Derivation completeness/explanation are regex/word-count proxies; a manual overlay applies only to the exact output it reviewed (0 applied, 0 stale and ignored).
- Expression equivalence is symbolic where possible, otherwise numeric at exact rational sample points (flagged when numeric-only).

