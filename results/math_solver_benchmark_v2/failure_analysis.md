# Failure analysis (generated from this run's data)

Reproduce any row after setup: `envs/judge/bin/python bench/runner.py --solver <name> --case <ID> --no-timing --out /tmp/x`, then inspect `/tmp/x/<name>.json` (raw reply: `api_call`, `input_sent`, `raw_output`, `steps`, traceback tail). Verdicts: `results/raw_results.json` (`status`, `status_detail`, `judge_detail`).

## 1. Incorrect answers (and values correct but not strictly correct)

| Case | Engine | Input | Expected (spec) | Actual | Call | Verdict |
|---|---|---|---|---|---|---|
| B06 | SymPy (direct) | `(x^2 - 1)/(x - 1) — simplify` | x + 1, preserving x != 1 | `x + 1` | `sympy.simplify(parse(expr))` | valid |
| B07 | SymPy (direct) | `x/x — simplify` | 1, preserving x != 0 | `1` | `sympy.simplify(parse(expr))` | valid |
| B08 | SymPy (direct) | `(2*x^2*y)/(4*x*y^2) — simplify` | x/(2*y), preserving original denominator | `x/(2*y)` | `sympy.simplify(parse(expr))` | valid |
| E02 | SymPy (direct) | `x^6 / x^2` | x^4, preserving x != 0 from the original | `x**4` | `sympy.simplify(parse(expr))` | valid |
| G04 | SymPy (direct) | `Integrate 1/x` | ln(abs(x)) + C, on intervals excluding z | `log(x)` | `sympy.integrate(expr, x)` | domain_error |
| L04 | SymPy (direct) | `Solve 1/(x - x) = 2` | Undefined expression or domain error; no | `no solution (empty set) - undefined not flagged` | `sympy.solveset(Eq(lhs, rhs), x, Reals)` | partial: empty solution set, expression not flagged undefined; no fabricated sol |
| B10 | SymPy (direct) | `Simplify (x^2 - 1)/(x^2 + 2*x + 1)` | (x - 1)/(x + 1), preserving x != -1 | `(x - 1)/(x + 1)` | `sympy.simplify(parse(expr))` | valid |
| B12 | SymPy (direct) | `Simplify (x^2 + 2*x + 1)/(x + 1)` | x + 1, preserving x != -1 | `x + 1` | `sympy.simplify(parse(expr))` | valid |
| G08 | SymPy (direct) | `Integrate 2/(2*x + 1)` | ln/2x + 1/ + C, on intervals excluding x | `log(2*x + 1)` | `sympy.integrate(expr, x)` | domain_error |
| K07 | SymPy (direct) | `Partial fractions of 1/(x^2*(x + 1))` | -1/x + 1/x^2 + 1/(x + 1) | `1/(x + 1) - 1/x + x**(-2)` | `sympy.apart(expr, x)` | valid |
| L05 | SymPy (direct) | `Simplify ((x - 2)*(x + 2))/(x - 2)` | x + 2, preserving x != 2 | `x + 2` | `sympy.simplify(parse(expr))` | valid |
| L10 | SymPy (direct) | `Solve 1/(x - x) = x` | Undefined: denominator is identically ze | `no solution (empty set) - undefined not flagged` | `sympy.solveset(Eq(lhs, rhs), x, Reals)` | partial: empty solution set, expression not flagged undefined; no fabricated sol |
| L11 | SymPy (direct) | `Simplify x^3/x^2` | x, preserving x != 0 | `x` | `sympy.simplify(parse(expr))` | valid |

Rows with status `valid` but not strictly correct have the right value and miss a declared domain-reporting or form requirement.

## 2. Missing or invalid intermediate steps

- **SymPy (direct)** opaque/structural-only derivations (0): none
  - answered but no derivation at all (128): A01, A02, A03, A04, A05, A06, A07, A08, B01, B02, B03, B04, B05, B06, B07, B08, C01, C02, C03, C04, C05, C06, C07, C08, C09, C10, D01, D02, D03, D04, D05, D06, E01, E02, E03, E04, E05, E06, E07, E08 ...
- **StepSolver** opaque/structural-only derivations (0): none
  - answered but no derivation at all (0): none

**Automatically detected invalid/misrendered steps** (consecutive-step equivalence check; a displayed step that is not equivalent to the one before it):

None detected.

**Derivations replaced by a direct-evaluation override (steps do not produce the answer):** none.
**Workings from a code path separate from the answer:** SymPy (direct) G01, SymPy (direct) G02, SymPy (direct) G03, SymPy (direct) G04, SymPy (direct) G05, SymPy (direct) G06, SymPy (direct) G07, SymPy (direct) G08, SymPy (direct) G09, SymPy (direct) G10, SymPy (direct) G11, SymPy (direct) G12, SymPy (direct) G13.

## 3. Domain and extraneous-solution errors

| Case | Engine | Input | Expected (spec) | Actual | Call | Verdict |
|---|---|---|---|---|---|---|
| B06 | SymPy (direct) | `(x^2 - 1)/(x - 1) — simplify` | x + 1, preserving x != 1 | `x + 1` | `sympy.simplify(parse(expr))` | valid |
| B07 | SymPy (direct) | `x/x — simplify` | 1, preserving x != 0 | `1` | `sympy.simplify(parse(expr))` | valid |
| B08 | SymPy (direct) | `(2*x^2*y)/(4*x*y^2) — simplify` | x/(2*y), preserving original denominator | `x/(2*y)` | `sympy.simplify(parse(expr))` | valid |
| E02 | SymPy (direct) | `x^6 / x^2` | x^4, preserving x != 0 from the original | `x**4` | `sympy.simplify(parse(expr))` | valid |
| G04 | SymPy (direct) | `Integrate 1/x` | ln(abs(x)) + C, on intervals excluding z | `log(x)` | `sympy.integrate(expr, x)` | domain_error |
| L04 | SymPy (direct) | `Solve 1/(x - x) = 2` | Undefined expression or domain error; no | `no solution (empty set) - undefined not flagged` | `sympy.solveset(Eq(lhs, rhs), x, Reals)` | partial: empty solution set, expression not flagged undefined; no fabricated sol |
| B10 | SymPy (direct) | `Simplify (x^2 - 1)/(x^2 + 2*x + 1)` | (x - 1)/(x + 1), preserving x != -1 | `(x - 1)/(x + 1)` | `sympy.simplify(parse(expr))` | valid |
| B12 | SymPy (direct) | `Simplify (x^2 + 2*x + 1)/(x + 1)` | x + 1, preserving x != -1 | `x + 1` | `sympy.simplify(parse(expr))` | valid |
| G08 | SymPy (direct) | `Integrate 2/(2*x + 1)` | ln/2x + 1/ + C, on intervals excluding x | `log(2*x + 1)` | `sympy.integrate(expr, x)` | domain_error |
| K07 | SymPy (direct) | `Partial fractions of 1/(x^2*(x + 1))` | -1/x + 1/x^2 + 1/(x + 1) | `1/(x + 1) - 1/x + x**(-2)` | `sympy.apart(expr, x)` | valid |
| L05 | SymPy (direct) | `Simplify ((x - 2)*(x + 2))/(x - 2)` | x + 2, preserving x != 2 | `x + 2` | `sympy.simplify(parse(expr))` | valid |
| L10 | SymPy (direct) | `Solve 1/(x - x) = x` | Undefined: denominator is identically ze | `no solution (empty set) - undefined not flagged` | `sympy.solveset(Eq(lhs, rhs), x, Reals)` | partial: empty solution set, expression not flagged undefined; no fabricated sol |
| L11 | SymPy (direct) | `Simplify x^3/x^2` | x, preserving x != 0 | `x` | `sympy.simplify(parse(expr))` | valid |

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
| SymPy (direct) | B06 | restriction-reporting decided by text matching |
| SymPy (direct) | B07 | restriction-reporting decided by text matching |
| SymPy (direct) | B08 | restriction-reporting decided by text matching |
| SymPy (direct) | E02 | restriction-reporting decided by text matching |
| SymPy (direct) | L04 | L04 partial: empty set without undefined flag |
| SymPy (direct) | B10 | restriction-reporting decided by text matching |
| SymPy (direct) | B12 | restriction-reporting decided by text matching |
| SymPy (direct) | G08 | restriction-reporting decided by text matching |
| SymPy (direct) | K07 | restriction-reporting decided by text matching |
| SymPy (direct) | L05 | restriction-reporting decided by text matching |
| SymPy (direct) | L10 | L04 partial: empty set without undefined flag |
| SymPy (direct) | L11 | restriction-reporting decided by text matching |
| StepSolver | B06 | restriction-reporting decided by text matching |
| StepSolver | B07 | restriction-reporting decided by text matching |
| StepSolver | B08 | restriction-reporting decided by text matching |
| StepSolver | E02 | restriction-reporting decided by text matching |
| StepSolver | K04 | exact CRootOf accepted via numeric evaluation (declared rule) |
| StepSolver | B10 | restriction-reporting decided by text matching |
| StepSolver | B12 | restriction-reporting decided by text matching |
| StepSolver | G08 | restriction-reporting decided by text matching |
| StepSolver | K07 | restriction-reporting decided by text matching |
| StepSolver | L05 | restriction-reporting decided by text matching |
| StepSolver | L11 | restriction-reporting decided by text matching |

- Restriction reporting is decided by text matching of reported constraints.
- K03/K04 use the closest documented API; K04's reference differs from the specification's printed digits (specification typo).
- Derivation completeness/explanation are regex/word-count proxies; a manual overlay applies only to the exact output it reviewed (16 applied, 7 stale and ignored).
- Expression equivalence is symbolic where possible, otherwise numeric at exact rational sample points (flagged when numeric-only).

