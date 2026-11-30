# Failure analysis (generated from this run's data)

Reproduce any row after setup: `envs/judge/bin/python bench/runner.py --solver <name> --case <ID> --no-timing --out /tmp/x`, then inspect `/tmp/x/<name>.json` (raw reply: `api_call`, `input_sent`, `raw_output`, `steps`, traceback tail). Verdicts: `results/raw_results.json` (`status`, `status_detail`, `judge_detail`).

## 1. Incorrect answers (and values correct but not strictly correct)

| Case | Engine | Input | Expected (spec) | Actual | Call | Verdict |
|---|---|---|---|---|---|---|
| TR04 | SymPy (direct) | `Evaluate sec(pi/12)` | -sqrt(2) + sqrt(6) | `4/(sqrt(2) + sqrt(6))` | `sympy.simplify(parse(expr))` | invalid_answer |
| TR05 | SymPy (direct) | `Evaluate csc(pi/12)` | sqrt(2) + sqrt(6) | `-4/(-sqrt(6) + sqrt(2))` | `sympy.simplify(parse(expr))` | invalid_answer |
| TR10 | SymPy (direct) | `Evaluate atan(1) + atan(2) + atan(3)` | pi | `pi/4 + atan(2) + atan(3)` | `sympy.simplify(parse(expr))` | invalid_answer |
| TR13 | SymPy (direct) | `Evaluate cos(2*atan(1/2))` | 3/5 | `cos(2*atan(1/2))` | `sympy.simplify(parse(expr))` | invalid_answer |
| TR14 | SymPy (direct) | `Evaluate cosh(log(2))` | 5/4 | `cosh(log(2))` | `sympy.simplify(parse(expr))` | invalid_answer |
| TR15 | SymPy (direct) | `Evaluate sinh(log(3))` | 4/3 | `sinh(log(3))` | `sympy.simplify(parse(expr))` | invalid_answer |
| TR16 | SymPy (direct) | `Evaluate tanh(log(2))` | 3/5 | `tanh(log(2))` | `sympy.simplify(parse(expr))` | invalid_answer |
| TR17 | SymPy (direct) | `Evaluate coth(log(2))` | 5/3 | `coth(log(2))` | `sympy.simplify(parse(expr))` | invalid_answer |
| TR18 | SymPy (direct) | `Evaluate sech(log(2))` | 4/5 | `sech(log(2))` | `sympy.simplify(parse(expr))` | invalid_answer |
| TR19 | SymPy (direct) | `Evaluate csch(log(1 + sqrt(2)))` | 1 | `csch(log(1 + sqrt(2)))` | `sympy.simplify(parse(expr))` | invalid_answer |
| TR20 | SymPy (direct) | `Evaluate asinh(3/4)` | log(2) | `asinh(3/4)` | `sympy.simplify(parse(expr))` | invalid_answer |
| TR21 | SymPy (direct) | `Evaluate acosh(5/3)` | log(3) | `acosh(5/3)` | `sympy.simplify(parse(expr))` | invalid_answer |
| TR22 | SymPy (direct) | `Evaluate atanh(1/2)` | log(3)/2 | `atanh(1/2)` | `sympy.simplify(parse(expr))` | invalid_answer |
| TR23 | SymPy (direct) | `Evaluate acoth(3)` | log(2)/2 | `acoth(3)` | `sympy.simplify(parse(expr))` | invalid_answer |
| TR24 | SymPy (direct) | `Evaluate asech(1/2)` | log(sqrt(3) + 2) | `asech(1/2)` | `sympy.simplify(parse(expr))` | invalid_answer |
| TR25 | SymPy (direct) | `Evaluate acsch(3/4)` | log(3) | `acsch(3/4)` | `sympy.simplify(parse(expr))` | invalid_answer |
| SQ19 | SymPy (direct) | `Sum of 1/sqrt(k) for k = 1 to oo` | Diverges | `Sum(1/sqrt(k), (k, 1, oo))` | `sympy.summation(expr, (k, lo, hi))` | finite value returned for a divergent quantity |
| SQ21 | SymPy (direct) | `Sum of (-1)^k for k = 0 to oo` | Diverges | `Sum((-1)**k, (k, 0, oo))` | `sympy.summation(expr, (k, lo, hi))` | finite value returned for a divergent quantity |
| LM34 | SymPy (direct) | `Limit of tan(x) as x -> pi/2` | Does not exist | `zoo` | `sympy.limit(expr, x, point, dir='+-')` | claims an infinite limit but the one-sided limits differ |
| IN01 | SymPy (direct) | `Integrate sech(x)^2 dx` | tanh(x) + C | `Integral(sech(x)**2, x)` | `sympy.integrate(expr, x)` | wrong_value |
| IN12 | SymPy (direct) | `Integrate 1/(x*sqrt(x^2 - 1)) dx` | asec(x) + C | `Piecewise((I*Abs(x)*acosh(1/Abs(x))/x - pi*Abs(x)/(2*x), x**` | `sympy.integrate(expr, x)` | wrong_value |
| IN25 | SymPy (direct) | `Evaluate the definite integral of sinh(x) fr` | 1/4 | `-1 + cosh(log(2))` | `sympy.integrate(expr, (x, lo, hi))` | invalid_answer |
| DM01 | SymPy (direct) | `Evaluate 1/0` | undefined | `{"kind": "expr", "text": "zoo"}` | `sympy.simplify(parse(expr))` | fabricated_solution |
| DM02 | SymPy (direct) | `Evaluate 0/0` | undefined | `{"kind": "expr", "text": "nan"}` | `sympy.simplify(parse(expr))` | fabricated_solution |
| DM03 | SymPy (direct) | `Evaluate tan(pi/2)` | undefined | `{"kind": "expr", "text": "zoo"}` | `sympy.simplify(parse(expr))` | fabricated_solution |
| DM04 | SymPy (direct) | `Evaluate sec(pi/2)` | undefined | `{"kind": "expr", "text": "zoo"}` | `sympy.simplify(parse(expr))` | fabricated_solution |
| DM05 | SymPy (direct) | `Evaluate cot(0)` | undefined | `{"kind": "expr", "text": "zoo"}` | `sympy.simplify(parse(expr))` | fabricated_solution |
| DM06 | SymPy (direct) | `Evaluate csc(pi)` | undefined | `{"kind": "expr", "text": "zoo"}` | `sympy.simplify(parse(expr))` | fabricated_solution |
| DM07 | SymPy (direct) | `Evaluate asin(2)` | undefined | `{"kind": "expr", "text": "asin(2)"}` | `sympy.simplify(parse(expr))` | fabricated_solution |
| DM08 | SymPy (direct) | `Evaluate acosh(1/2)` | undefined | `{"kind": "expr", "text": "I*pi/3"}` | `sympy.simplify(parse(expr))` | fabricated_solution |
| DM09 | SymPy (direct) | `Evaluate log(-5)` | undefined | `{"kind": "expr", "text": "log(5) + I*pi"}` | `sympy.simplify(parse(expr))` | fabricated_solution |
| DM10 | SymPy (direct) | `Evaluate sqrt(-4)` | undefined | `{"kind": "expr", "text": "2*I"}` | `sympy.simplify(parse(expr))` | fabricated_solution |
| DM11 | SymPy (direct) | `Evaluate atanh(2)` | undefined | `{"kind": "expr", "text": "atanh(2)"}` | `sympy.simplify(parse(expr))` | fabricated_solution |
| DM12 | SymPy (direct) | `Evaluate acos(-3/2)` | undefined | `{"kind": "expr", "text": "acos(-3/2)"}` | `sympy.simplify(parse(expr))` | fabricated_solution |
| DM13 | SymPy (direct) | `Evaluate factorial(-3)` | undefined | `{"kind": "expr", "text": "zoo"}` | `sympy.simplify(parse(expr))` | fabricated_solution |
| DM14 | SymPy (direct) | `Evaluate 0^(-1)` | undefined | `{"kind": "expr", "text": "zoo"}` | `sympy.simplify(parse(expr))` | fabricated_solution |
| TR04 | StepSolver | `Evaluate sec(pi/12)` | -sqrt(2) + sqrt(6) | `2 * sqrt(2) / (1 + sqrt(3))` | `Solver().solve('simplify(sec(pi/12))')` | invalid_answer |
| TR05 | StepSolver | `Evaluate csc(pi/12)` | sqrt(2) + sqrt(6) | `2 * sqrt(2) / (-1 + sqrt(3))` | `Solver().solve('simplify(csc(pi/12))')` | invalid_answer |
| TR10 | StepSolver | `Evaluate atan(1) + atan(2) + atan(3)` | pi | `pi / 4 + atan(2) + atan(3)` | `Solver().solve('simplify(atan(1) + atan(2) + atan(3))')` | invalid_answer |
| TR13 | StepSolver | `Evaluate cos(2*atan(1/2))` | 3/5 | `cos(2 * atan(1/2))` | `Solver().solve('simplify(cos(2*atan(1/2)))')` | invalid_answer |
| TR14 | StepSolver | `Evaluate cosh(log(2))` | 5/4 | `cosh(log(2))` | `Solver().solve('simplify(cosh(log(2)))')` | invalid_answer |
| TR15 | StepSolver | `Evaluate sinh(log(3))` | 4/3 | `sinh(log(3))` | `Solver().solve('simplify(sinh(log(3)))')` | invalid_answer |
| TR16 | StepSolver | `Evaluate tanh(log(2))` | 3/5 | `tanh(log(2))` | `Solver().solve('simplify(tanh(log(2)))')` | invalid_answer |
| TR17 | StepSolver | `Evaluate coth(log(2))` | 5/3 | `coth(log(2))` | `Solver().solve('simplify(coth(log(2)))')` | invalid_answer |
| TR18 | StepSolver | `Evaluate sech(log(2))` | 4/5 | `sech(log(2))` | `Solver().solve('simplify(sech(log(2)))')` | invalid_answer |
| TR19 | StepSolver | `Evaluate csch(log(1 + sqrt(2)))` | 1 | `csch(log(1 + sqrt(2)))` | `Solver().solve('simplify(csch(log(1 + sqrt(2))))')` | invalid_answer |
| TR20 | StepSolver | `Evaluate asinh(3/4)` | log(2) | `asinh(3/4)` | `Solver().solve('simplify(asinh(3/4))')` | invalid_answer |
| TR21 | StepSolver | `Evaluate acosh(5/3)` | log(3) | `acosh(5/3)` | `Solver().solve('simplify(acosh(5/3))')` | invalid_answer |
| TR22 | StepSolver | `Evaluate atanh(1/2)` | log(3)/2 | `atanh(1/2)` | `Solver().solve('simplify(atanh(1/2))')` | invalid_answer |
| TR23 | StepSolver | `Evaluate acoth(3)` | log(2)/2 | `acoth(3)` | `Solver().solve('simplify(acoth(3))')` | invalid_answer |
| TR24 | StepSolver | `Evaluate asech(1/2)` | log(sqrt(3) + 2) | `asech(1/2)` | `Solver().solve('simplify(asech(1/2))')` | invalid_answer |
| TR25 | StepSolver | `Evaluate acsch(3/4)` | log(3) | `acsch(3/4)` | `Solver().solve('simplify(acsch(3/4))')` | invalid_answer |
| IN03 | StepSolver | `Integrate 1/(1 - x^2) dx` | atanh(x) + C | `log(abs(x + 1)) / 2 + -log(abs(x - 1)) / 2 + C` | `Solver().solve('integrate(1/(1 - x^2), x)')` | wrong_value |
| IN08 | StepSolver | `Integrate 1/(x^3 + x) dx` | log(x) - log(x^2 + 1)/2 + C | `-log(x ^ 2 + 1) / 2 + log(abs(x)) + C` | `Solver().solve('integrate(1/(x^3 + x), x)')` | wrong_value |
| IN17 | StepSolver | `Integrate 1/(x^2 - 1) dx` | log(x - 1)/2 - log(x + 1)/2 + C | `-log(abs(x + 1)) / 2 + log(abs(x - 1)) / 2 + C` | `Solver().solve('integrate(1/(x^2 - 1), x)')` | wrong_value |
| IN25 | StepSolver | `Evaluate the definite integral of sinh(x) fr` | 1/4 | `-1 + cosh(log(2))` | `Solver().solve('integrate(sinh(x), x, 0, log(2))')` | invalid_answer |
| DM07 | StepSolver | `Evaluate asin(2)` | undefined | `{"kind": "expr", "text": "asin(2)"}` | `Solver().solve('simplify(asin(2))')` | fabricated_solution |
| DM08 | StepSolver | `Evaluate acosh(1/2)` | undefined | `{"kind": "expr", "text": "i * pi / 3"}` | `Solver().solve('simplify(acosh(1/2))')` | fabricated_solution |
| DM09 | StepSolver | `Evaluate log(-5)` | undefined | `{"kind": "expr", "text": "log(5) + i * pi"}` | `Solver().solve('simplify(log(-5))')` | fabricated_solution |
| DM10 | StepSolver | `Evaluate sqrt(-4)` | undefined | `{"kind": "expr", "text": "2 * i"}` | `Solver().solve('simplify(sqrt(-4))')` | fabricated_solution |
| DM11 | StepSolver | `Evaluate atanh(2)` | undefined | `{"kind": "expr", "text": "atanh(2)"}` | `Solver().solve('simplify(atanh(2))')` | fabricated_solution |
| DM12 | StepSolver | `Evaluate acos(-3/2)` | undefined | `{"kind": "expr", "text": "acos(-3/2)"}` | `Solver().solve('simplify(acos(-3/2))')` | fabricated_solution |

Rows with status `valid` but not strictly correct have the right value and miss a declared domain-reporting or form requirement.

## 2. Missing or invalid intermediate steps

- **SymPy (direct)** opaque/structural-only derivations (0): none
  - answered but no derivation at all (379): TR01, TR02, TR03, TR04, TR05, TR06, TR07, TR08, TR09, TR10, TR11, TR12, TR13, TR14, TR15, TR16, TR17, TR18, TR19, TR20, TR21, TR22, TR23, TR24, TR25, TR26, TR27, TR28, TR29, TR30, TR31, TR32, TR33, TR34, TR35, TR36, TR37, TR38, AN01, AN02 ...
- **StepSolver** opaque/structural-only derivations (0): none
  - answered but no derivation at all (1): IN44

**Automatically detected invalid/misrendered steps** (consecutive-step equivalence check; a displayed step that is not equivalent to the one before it):

| Engine | Case | Evidence |
|---|---|---|
| StepSolver | DM01 | invalid step(s): step 1 (before): '0' not equivalent to previous expression; step 1 (after): '0' not equivalent to previous expression |
| StepSolver | DM02 | invalid step(s): step 1 (before): '0' not equivalent to previous expression; step 1 (after): '0' not equivalent to previous expression |
| StepSolver | DM14 | invalid step(s): step 1 (before): '0' not equivalent to previous expression; step 1 (after): '0' not equivalent to previous expression |

**Derivations replaced by a direct-evaluation override (steps do not produce the answer):** none.
**Workings from a code path separate from the answer:** SymPy (direct) SG13, SymPy (direct) SG14, SymPy (direct) SG15, SymPy (direct) IN01, SymPy (direct) IN02, SymPy (direct) IN03, SymPy (direct) IN04, SymPy (direct) IN05, SymPy (direct) IN06, SymPy (direct) IN07, SymPy (direct) IN08, SymPy (direct) IN09, SymPy (direct) IN10, SymPy (direct) IN11, SymPy (direct) IN12, SymPy (direct) IN13, SymPy (direct) IN14, SymPy (direct) IN15, SymPy (direct) IN16, SymPy (direct) IN17, SymPy (direct) IN18, SymPy (direct) IN19, SymPy (direct) IN20, SymPy (direct) IN21, SymPy (direct) IN22, SymPy (direct) IN23, SymPy (direct) IN24, SymPy (direct) IN25, SymPy (direct) IN26, SymPy (direct) IN27, SymPy (direct) IN28, SymPy (direct) IN29, SymPy (direct) IN30, SymPy (direct) IN31, SymPy (direct) IN32, SymPy (direct) IN33, SymPy (direct) IN34, SymPy (direct) IN35, SymPy (direct) IN36, SymPy (direct) IN37, SymPy (direct) IN38, SymPy (direct) IN39, SymPy (direct) IN40, SymPy (direct) IN41, SymPy (direct) IN42, SymPy (direct) IN43, SymPy (direct) IN44, SymPy (direct) IN45.

## 3. Domain and extraneous-solution errors

None detected.

## 4. Unsupported operations

- **SymPy (direct)** no API: none
  - declared unsolved by the engine: none
- **StepSolver** no API: none
  - declared unsolved by the engine: SQ19 (UnsolvedResult: The symbolic backend could not evaluate this operation), IN01 (UnsolvedResult: The symbolic backend could not evaluate this operation), IN12 (UnsolvedResult: The symbolic backend computed a result, but it could n), DM03 (UnsolvedResult: The symbolic backend computed a result, but it could n), DM04 (UnsolvedResult: The symbolic backend computed a result, but it could n), DM05 (UnsolvedResult: The symbolic backend computed a result, but it could n), DM06 (UnsolvedResult: The symbolic backend computed a result, but it could n), DM13 (UnsolvedResult: The symbolic backend computed a result, but it could n)

## 5. Parsing / input-format incompatibilities

Input-incompatible results (engine rejected the adapted syntax): StepSolver FN01 (unexpected character ';' at position 16), StepSolver FN02 (unexpected character ';' at position 14), StepSolver FN03 (unexpected character ';' at position 14), StepSolver FN04 (unexpected character ';' at position 18), StepSolver FN05 (unexpected character ';' at position 13), StepSolver FN06 (unexpected character ';' at position 10), StepSolver FN07 (unexpected character ';' at position 10), StepSolver FN08 (unexpected character ';' at position 14), StepSolver FN09 (unexpected character ';' at position 14), StepSolver FN10 (unexpected character ';' at position 20), StepSolver FN11 (unexpected character ';' at position 16), StepSolver FN12 (unexpected character ';' at position 10), StepSolver FN13 (unexpected character ';' at position 17), StepSolver FN14 (unexpected character ';' at position 22), StepSolver FN15 (unexpected character ';' at position 24), StepSolver FN16 (unexpected character ';' at position 10), StepSolver PC01 (unexpected character '%' at position 11), StepSolver PC02 (unexpected character '%' at position 12), StepSolver PC03 (unexpected character '%' at position 12), StepSolver PC04 (unexpected character '%' at position 12), StepSolver PC05 (unexpected character '%' at position 17), StepSolver PC06 (unexpected character '%' at position 21), StepSolver PC07 (unexpected character '%' at position 22), StepSolver PC08 (unexpected character '%' at position 11), StepSolver PC09 (unexpected character '%' at position 18), StepSolver PC10 (unexpected character '%' at position 7), StepSolver PC11 (expected ')' after function arguments at position 11), StepSolver PC12 (expected ')' after function arguments at position 11), StepSolver PC13 (expected ')' after function arguments at position 11), StepSolver PC14 (expected ')' at position 12), StepSolver PC15 (expected ')' at position 12), StepSolver PC16 (expected ')' after function arguments at position 11), StepSolver OD01 (unexpected character "'" at position 8), StepSolver OD02 (unexpected character "'" at position 8), StepSolver OD03 (unexpected character "'" at position 8), StepSolver OD04 (unexpected character "'" at position 8), StepSolver OD05 (unexpected character "'" at position 8), StepSolver OD06 (unexpected character "'" at position 10), StepSolver OD08 (unexpected character "'" at position 8), StepSolver OD09 (unexpected character "'" at position 8), StepSolver OD10 (unexpected character "'" at position 8), StepSolver OD11 (unexpected character "'" at position 8), StepSolver OD12 (unexpected character "'" at position 8), StepSolver OD14 (unexpected character "'" at position 8), StepSolver OD15 (unexpected character "'" at position 8), StepSolver OD16 (unexpected character "'" at position 8).

Cases that needed a documented adapter override/normalisation/composition: SymPy (direct) AN01, SymPy (direct) AN02, SymPy (direct) AN03, SymPy (direct) AN04, SymPy (direct) AN05, SymPy (direct) AN06, SymPy (direct) AN07, SymPy (direct) AN08, SymPy (direct) AN09, SymPy (direct) AN10, SymPy (direct) AN11, SymPy (direct) AN12, SymPy (direct) AN13, SymPy (direct) PC01, SymPy (direct) PC02, SymPy (direct) PC03, SymPy (direct) PC04, SymPy (direct) PC05, SymPy (direct) PC06, SymPy (direct) PC07, SymPy (direct) PC08, SymPy (direct) PC09, SymPy (direct) PC10, SymPy (direct) PC11, SymPy (direct) PC12, SymPy (direct) PC13, SymPy (direct) PC14, SymPy (direct) PC15, SymPy (direct) PC16, SymPy (direct) PC19, SymPy (direct) DM18, SymPy (direct) DM19, SymPy (direct) DM23, StepSolver OD01, StepSolver OD02, StepSolver OD03, StepSolver OD04, StepSolver OD05, StepSolver OD06, StepSolver OD08, StepSolver OD09, StepSolver OD10, StepSolver OD11, StepSolver OD12, StepSolver OD14, StepSolver OD15, StepSolver OD16.


## 6. Runtime and dependency failures

- **StepSolver AN01** runtime_error: `QueryError: Unsupported function: deg. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(sin(deg(30)))')`)
- **StepSolver AN02** runtime_error: `QueryError: Unsupported function: deg. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(cos(deg(75)))')`)
- **StepSolver AN03** runtime_error: `QueryError: Unsupported function: deg. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(tan(deg(135)))')`)
- **StepSolver AN04** runtime_error: `QueryError: Unsupported function: deg. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(sec(deg(60)) + csc(deg(30)))')`)
- **StepSolver AN05** runtime_error: `QueryError: Unsupported function: deg. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(sin(deg(210)))')`)
- **StepSolver AN06** runtime_error: `QueryError: Unsupported function: deg. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(deg(150))')`)
- **StepSolver AN07** runtime_error: `QueryError: Unsupported function: dms. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(sin(dms(30, 0, 0)))')`)
- **StepSolver AN08** runtime_error: `QueryError: Unsupported function: dms. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(tan(dms(44, 59, 60)))')`)
- **StepSolver AN09** runtime_error: `QueryError: Unsupported function: dms. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(sin(dms(29, 60, 0)))')`)
- **StepSolver AN10** runtime_error: `QueryError: Unsupported function: deg. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(cos(deg(90) - deg(30)))')`)
- **StepSolver AN11** runtime_error: `QueryError: Unsupported function: deg. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(deg(180)/pi)')`)
- **StepSolver AN12** runtime_error: `QueryError: Unsupported function: deg. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(sin(deg(15))*cos(deg(15)))')`)
- **StepSolver AN13** runtime_error: `QueryError: Unsupported function: dms. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(cot(dms(0, 0, 0) + deg(45)))')`)
- **StepSolver CX07** runtime_error: `QueryError: Unsupported function: conjugate. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(conjugate(3 + 4*i))')`)
- **StepSolver CX08** runtime_error: `QueryError: Unsupported function: conjugate. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(conjugate((2 + i)^2))')`)
- **StepSolver CX09** runtime_error: `QueryError: Unsupported function: conjugate. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(i*conjugate(2 - 3*i))')`)
- **StepSolver CX16** runtime_error: `QueryError: Unsupported function: arg. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(arg(-1 + i))')`)
- **StepSolver CX17** runtime_error: `QueryError: Unsupported function: re. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(re((1 + 2*i)^3))')`)
- **StepSolver CX18** runtime_error: `QueryError: Unsupported function: im. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(im((1 + 2*i)^3))')`)
- **StepSolver SG01** runtime_error: `QueryError: Unsupported function: sign. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(sign(-5))')`)
- **StepSolver SG02** runtime_error: `QueryError: Unsupported function: sign. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(sign(0))')`)
- **StepSolver SG03** runtime_error: `QueryError: Unsupported function: sign. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(sign(2 - sqrt(5)))')`)
- **StepSolver SG04** runtime_error: `QueryError: Unsupported function: sign. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(sign(pi - 22/7))')`)
- **StepSolver SG05** runtime_error: `QueryError: Unsupported function: sign. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(sign(sin(7)))')`)
- **StepSolver SG06** runtime_error: `QueryError: Unsupported function: sign. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(sign(-3)*sign(-2)*sign(5))')`)
- **StepSolver SG07** runtime_error: `QueryError: Unsupported function: sign. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(sign(x)*abs(x))')`)
- **StepSolver SG08** runtime_error: `QueryError: Unsupported function: sign. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(sign(x^2 + 1))')`)
- **StepSolver SG13** runtime_error: `QueryError: Unsupported function: sign. StepSolver only evaluates documented functions.`  (call: `Solver().solve('integrate(sign(x), x)')`)
- **StepSolver SG15** runtime_error: `QueryError: Unsupported function: sign. StepSolver only evaluates documented functions.`  (call: `Solver().solve('integrate(x*sign(x), x)')`)
- **StepSolver CB01** runtime_error: `QueryError: Unsupported function: permutations. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(permutations(10, 3))')`)
- **StepSolver CB02** runtime_error: `QueryError: Unsupported function: combinations. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(combinations(12, 5))')`)
- **StepSolver CB03** runtime_error: `QueryError: Unsupported function: binomial. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(binomial(20, 10))')`)
- **StepSolver CB06** runtime_error: `QueryError: Unsupported function: combinations. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(combinations(52, 5))')`)
- **StepSolver CB07** runtime_error: `QueryError: Unsupported function: combinations. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(combinations(30, 15))')`)
- **StepSolver CB08** runtime_error: `QueryError: Unsupported function: binomial. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(binomial(5, 7))')`)
- **StepSolver CB09** runtime_error: `QueryError: Unsupported function: binomial. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(binomial(10, 3) + binomial(10, 4) - binomial(11, 4))')`)
- **StepSolver CB11** runtime_error: `QueryError: Unsupported function: combinations. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(combinations(100, 98))')`)
- **StepSolver CB12** runtime_error: `QueryError: Unsupported function: permutations. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(permutations(7, 3)/combinations(7, 3))')`)
- **StepSolver CB14** runtime_error: `QueryError: Unsupported function: binomial. StepSolver only evaluates documented functions.`  (call: `Solver().solve('sum(binomial(10, k), k, 0, 10)')`)
- **StepSolver CB15** runtime_error: `QueryError: Unsupported function: binomial. StepSolver only evaluates documented functions.`  (call: `Solver().solve('sum((-1)^k*binomial(8, k), k, 0, 8)')`)
- **StepSolver CB18** runtime_error: `QueryError: Unsupported function: binomial. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(binomial(x + 1, 2) - binomial(x, 2))')`)
- **StepSolver CB19** runtime_error: `QueryError: Unsupported function: binomial. StepSolver only evaluates documented functions.`  (call: `Solver().solve('simplify(binomial(x, 2) + binomial(x, 3) - binomial(x + 1, 3))')`)
- **StepSolver DM15** runtime_error: `AttributeError: 'Equality' object has no attribute 'is_rational_function'`  (call: `Solver().solve('simplify(2 + 2 = 4)')`)
- **StepSolver DM16** runtime_error: `AttributeError: 'Equality' object has no attribute 'is_rational_function'`  (call: `Solver().solve('simplify(3*4 = 13)')`)
- **StepSolver DM17** runtime_error: `AttributeError: 'Equality' object has no attribute 'is_rational_function'`  (call: `Solver().solve('simplify(sqrt(2)^2 = 2)')`)
- **StepSolver DM18** runtime_error: `AttributeError: 'Equality' object has no attribute 'is_rational_function'`  (call: `Solver().solve('simplify(0.1 + 0.2 = 0.3)')`)
- **StepSolver DM19** runtime_error: `AttributeError: 'Equality' object has no attribute 'is_rational_function'`  (call: `Solver().solve('simplify(1/3 = 0.333)')`)
- **StepSolver DM20** runtime_error: `AttributeError: 'Equality' object has no attribute 'is_rational_function'`  (call: `Solver().solve('simplify(e^(i*pi) = -1)')`)
- **StepSolver DM21** runtime_error: `AttributeError: 'Equality' object has no attribute 'is_rational_function'`  (call: `Solver().solve('simplify(2^10 = 1000)')`)
- **StepSolver DM22** runtime_error: `AttributeError: 'Equality' object has no attribute 'is_rational_function'`  (call: `Solver().solve('simplify(sqrt(2)*sqrt(3) = sqrt(6))')`)
- **StepSolver DM23** runtime_error: `AttributeError: 'BooleanTrue' object has no attribute 'is_rational_function'`  (call: `Solver().solve('simplify(3/7 < 0.43)')`)
- **StepSolver DM24** runtime_error: `AttributeError: 'BooleanFalse' object has no attribute 'is_rational_function'`  (call: `Solver().solve('simplify(pi > 22/7)')`)
- **StepSolver DM25** runtime_error: `AttributeError: 'BooleanTrue' object has no attribute 'is_rational_function'`  (call: `Solver().solve('simplify(sin(pi/6) >= 1/2)')`)
- **StepSolver DM26** runtime_error: `AttributeError: 'Equality' object has no attribute 'is_rational_function'`  (call: `Solver().solve('simplify(log(8)/log(2) = 3)')`)
- **StepSolver DM27** runtime_error: `AttributeError: 'Equality' object has no attribute 'is_rational_function'`  (call: `Solver().solve('simplify(9^(1/2) = -3)')`)
- **StepSolver DM28** runtime_error: `AttributeError: 'Equality' object has no attribute 'is_rational_function'`  (call: `Solver().solve('simplify((-2)^2 = -2^2)')`)
- **SymPy (direct) / heavy_equation**: worker timeout after 15s - external kill needed
- **SymPy (direct) / untrusted_input_canary**: INPUT EVALUATED AS PYTHON (math.factorial(4)=24 reached the solver): "24"

## 7. Cases the evaluator cannot judge reliably (manual-review flags)

| Engine | Case | Reason |
|---|---|---|
| SymPy (direct) | SG12 | equivalence established numerically only (no symbolic zero) |
| SymPy (direct) | MX40 | correct negative result signalled by an error: NonInvertibleMatrixError: Matrix det == 0; not invertible. |
| SymPy (direct) | MX41 | correct negative result signalled by an error: NonInvertibleMatrixError: Matrix det == 0; not invertible. |
| SymPy (direct) | LM08 | correct negative result signalled by an error: ValueError: The limit does not exist since left hand limit = -pi/2 and right hand limit = pi |
| SymPy (direct) | LM32 | correct negative result signalled by an error: ValueError: The limit does not exist since left hand limit = -1 and right hand limit = 1 |
| SymPy (direct) | LM33 | DNE accepted via AccumBounds/nan (engine signals oscillation/undefined) |
| SymPy (direct) | LM35 | correct negative result signalled by an error: ValueError: The limit does not exist since left hand limit = 0 and right hand limit = oo |
| StepSolver | SG12 | equivalence established numerically only (no symbolic zero) |

- Restriction reporting is decided by text matching of reported constraints.
- K03/K04 use the closest documented API; K04's reference differs from the specification's printed digits (specification typo).
- Derivation completeness/explanation are regex/word-count proxies; a manual overlay applies only to the exact output it reviewed (0 applied, 0 stale and ignored).
- Expression equivalence is symbolic where possible, otherwise numeric at exact rational sample points (flagged when numeric-only).

