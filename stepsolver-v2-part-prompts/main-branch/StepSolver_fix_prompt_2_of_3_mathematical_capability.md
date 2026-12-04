# StepSolver fix prompt 2/3 - Mathematical capability (sign, complex parts, exact closed forms, unsolved calculus, function-registry parity)

**Target:** `github.com/Jayfraggs/stepsolver`, branch `main` (reviewed at commit `67824e9`; the engine still reports version `0.1.0`).
**Run order:** prompt 1 -> prompt 2 -> prompt 3. Check `git log` to see which earlier prompts are already merged; do not redo them and do not undo them.
**Goal:** every benchmark suite (V1 core 72, V2 stress 141, Hard 89, V3 capability 427) at 100% strictly-correct, honesty 100, all hard gates passing - achieved by **general mechanisms**, so that any similar question (not only the benchmark ones) is handled.

## 0. Read first (mandatory)
1. `AGENTS.md` - the project's rules. Key points you must obey: StepSolver teaches (an exact answer without a substantive derivation is a defect); one meaningful transformation per step; no opaque "simplify / collect / Compute exact result" steps; regressions must cover *the reported expression AND nearby structural or parameter variations*; fuzz or systematically vary coefficients, shifts, bounds, functions and equivalent forms when extending a family.
2. `docs/domains.md`, `docs/solution-sets.md`, `docs/interval-notation.md`, `docs/trigonometry.md`, `docs/series-convergence-tests.md`, `docs/capability-matrix.md`, `docs/isolated-runner.md`, `docs/decisions/`, `CHANGELOG.md`.
3. The problems below were measured by an external benchmark. The failing inputs are tabulated with their exact queries and the current (verified) behaviour. Code pointers were verified at `67824e9`; **re-verify every pointer with grep** before relying on a line number.
4. Case ids (e.g. `DM07`) are given only so you can find them in the benchmark; **never reference an id or a literal benchmark value in production code**.

## 1. The generalization contract (applies to every item in this prompt)
**Fix the mechanism, not the case.** For each issue: find the *family* of inputs it belongs to, implement the fix at the level of a registry / rule table / AST-level algorithm that serves the whole family, and prove it with tests that go well beyond the reported inputs.

**Forbidden** (any of these = the work is rejected):
- branching on benchmark ids, on exact query strings, or on specific numeric values that appear in the benchmark;
- special-casing a particular function/argument pair instead of extending the rule that governs the whole function family;
- editing, deleting, skipping or `xfail`-ing existing tests, relaxing a threshold, or changing a benchmark's expected value to make something pass (if you believe an expectation is *wrong*, stop and report it with evidence - do not change it);
- broad `except Exception` that hides a failure, or returning a plausible-looking value when the engine is not sure;
- breaking public result types/payloads without an explicit, documented, additive schema change (`SCHEMA_VERSION` rules are in `docs/schemas`).

**Test protocol for every item** (write the tests *first*, watch them fail, then implement):
1. *Reproduce*: one failing test per reported input, using the public API (`Solver().solve(...)`, `stepsolver.solve/preview/explain`, and the CLI where relevant).
2. *Family*: parametrized tests over the whole family (the "generalization matrix" of each item lists the minimum).
3. *Property*: seeded randomized tests (fixed seed, printed on failure) whose oracle is **independent of the code under test** - exact `fractions.Fraction`/own small interpreters, or `mpmath` at >= 40 digits. Never use SymPy re-evaluating the same path as the oracle.
4. *Negative controls*: inputs that must still be rejected / left unsolved / reported undefined, and inputs that must **not** change (guard against over-eager rewrites).
5. *Held-out probe list*: **before** you implement an item, write >= 20 additional inputs of your own for it that are not in this prompt; after implementing, run them and include the results in your final report (pass/fail and, for failures, why).

**Honesty rule.** If the engine cannot decide or verify, it returns a typed non-answer (`UnsolvedResult` with a `reason_code`, `UndefinedResult`, `DivergentResult`) - never a guess, never a SymPy artefact (`zoo`, `nan`, `AccumBounds`, `Integral(...)`, unevaluated `Sum(...)`) presented as an answer.

**Steps rule.** Every new exact path ships with human steps per `AGENTS.md` (>= 2 meaningful steps unless the input is atomic). Do not use the generic fallbacks (`Verify the exact result`, `Apply algebraic identities`, `Compute exact result`).

**Docs.** Update the relevant `docs/*.md`, `docs/capability-matrix.md`, `CHANGELOG.md` (under the in-progress `0.2.0` heading once it exists) and any JSON schema/serialization docs you touch.

**Quality gate (AGENTS.md):** focused regressions, the full pytest suite, Ruff (check + format), mypy, Pyright, ty, `poetry check`, `git diff --check`; plus `make bench` (the internal harness over `benchmarks/*.jsonl`) must not regress.

## 2. How to report (final message)
For every issue: (a) was the root cause what this prompt says? if not, what was it; (b) the general mechanism you built (files/functions); (c) tests added (counts, families, seeds); (d) held-out probe results; (e) behaviour deltas on the reported inputs; (f) anything you could not fix and why. Then paste the quality-gate summary. **Stop and report** (do not improvise) if a requirement conflicts with `AGENTS.md`, if a benchmark expectation looks mathematically wrong, or if a fix would need a breaking public-API change.


**Prerequisite:** prompt 1 is merged (typed `UnsolvedResult` for unsupported inputs, the shared real-domain/pole rule registry, certified exact-then-interval decisions, interval-wise verification, `capabilities()` with executable probes). If any of that is missing, build the minimal shared piece first (suggested: `src/stepsolver/certified.py` for certified sign/zero decisions, reused by `domain_rules.py`) and say so in your report - do not duplicate logic.

## 3. What this prompt must deliver (scoreboard)
| Metric (external benchmark) | Now | Required |
|---|---|---|
| V3 `SG` sign/abs/piecewise | 5/15 | **15/15** |
| V3 `CX` complex numbers | 21/27 | **27/27** |
| V3 `TR` reciprocal/inverse/hyperbolic | 22/38 | **38/38** (incl. exact closed forms) |
| V3 `SQ` sums/series | 35/36 | **36/36** |
| V3 `IN` integration | 42/45 | **45/45** (with prompt 1's verification fix) |
| `capabilities()` flags | `sign`, `conjugate`, hyperbolic/inverse closed forms, `combinatorics` (in expressions) = false | flipped to **true**, each backed by passing probes |
| V1, V2, Hard | 100% | unchanged |
Order of work: **13 -> 3 -> 4 -> 5 -> 6** (the function registry first, because 3, 4 and 5 add to it). Every new rule ships with human steps (see section 9).

---
## 4. Issue 13 (extra) - function registry parity: operations vs expressions
**Evidence.** `binomial(n,k)`, `permutations(n,k)`, `combinations(n,k)` work as top-level operations but `simplify(binomial(5,2))` and `sum(binomial(10,k), k, 0, 10)` answer `Unsupported function: binomial` (typed after prompt 1, still unsupported). `sign`, `conjugate`, `re`, `im`, `arg` are missing in the same way (issues 3 and 4).
**Root cause (verified).** Function names live in several independent tables: `_UNARY_FUNCTIONS` and `_SUPPORTED_FUNCTION_NAMES` in `sympy_conversion.py` (forward and reverse conversion), the MathJSON head table in `mathjson.py`, the LaTeX name table in `latex.py`, `unsupported_function_name`/`_unsupported_function_reason` in `sympy_support.py`/`sympy_backend.py`, plus README/docs. Nothing forces them to agree.
**Required.**
1. Introduce one declarative **`FunctionSpec` table** (name, aliases, arity, SymPy function, reverse mapping, MathJSON head(s), LaTeX template, real-domain rule key, derivative hook, one-line description) and generate or validate every other table from it. A test asserts that every function in the table is accepted by the parser, the converter in both directions, MathJSON, LaTeX and the docs list; and that every function *example in README/docs* parses (docs-as-tests).
2. Add `binomial`, `permutations`/`nPr`, `combinations`/`nCr`/`choose` (and keep `factorial`, `!`) as first-class expression functions with the documented semantics (integer arguments, `k > n` or negative `k` -> 0 for binomial; symbolic arguments stay symbolic). They must work **inside** sums, equations, simplification and calculus, not only as top-level operations.
3. Steps (examples, adapt generally): `nPr = n!/(n-r)!` then cancel to the falling product (`10*9*8`); `nCr` via `n!/(r!(n-r)!)` and the symmetry `C(n,k) = C(n,n-k)` to shorten; Pascal's rule `C(n,k)+C(n,k+1) = C(n+1,k+1)`; binomial theorem for `sum(binomial(n,k), k, 0, n) = 2^n` and the alternating sum `= 0` for `n >= 1`.
**Generalization matrix.** numeric: all `n <= 40`, `k` in `-2..n+2` against an independent `math.comb`/`math.perm` oracle; large values (`binomial(100,50)`, `permutations(30,15)`); symbolic: `binomial(x+1,2) - binomial(x,2) = x`, `factorial(x+2)/factorial(x) = (x+1)*(x+2)`, `binomial(x,2) + binomial(x,3) - binomial(x+1,3) = 0`; inside sums: `sum(binomial(10,k), k, 0, 10)`, `sum((-1)^k*binomial(8,k), k, 0, 8)`, `sum(k*binomial(n,k), k, 0, n)`; inside equations: `solve(binomial(x,2) = 21, x)`.

---
## 5. Issue 3 - `sign` is unsupported
**Evidence.** `Unsupported function: sign` for SG01-SG08, SG13, SG15:
| Case | Query | Expected |
|---|---|---|
| SG01 | `simplify(sign(-5))` | `-1` |
| SG02 | `simplify(sign(0))` | `0` |
| SG03 | `simplify(sign(2 - sqrt(5)))` | `-1` |
| SG04 | `simplify(sign(pi - 22/7))` | `-1` |
| SG05 | `simplify(sign(sin(7)))` | `1` |
| SG06 | `simplify(sign(-3)*sign(-2)*sign(5))` | `1` |
| SG07 | `simplify(sign(x)*abs(x))` | `x` |
| SG08 | `simplify(sign(x^2 + 1))` | `1` |
| SG13 | `integrate(sign(x), x)` | `abs(x) + C` |
| SG15 | `integrate(x*sign(x), x)` | `x*abs(x)/2 + C` |
**Required semantics.** First-class `sign` (alias `sgn`) added through the `FunctionSpec` table: parser, converter (both directions), MathJSON head `Sign`, LaTeX (`\operatorname{sgn}`), formatter, docs.
1. **Constants are decided exactly, never guessed.** Use the certified decision procedure (exact algebraic/rational arithmetic, minimal polynomials for algebraic numbers, then interval arithmetic with precision escalation to a cap). If the sign cannot be established, return `UnsolvedResult(reason_code="sign_undecidable")`; **a numerically tiny value is never proof of zero** (`sign(sqrt(3)+sqrt(2)-sqrt(5+2*sqrt(6)))` is exactly 0 and must be proven so).
2. REAL domain: `-1/0/1`. COMPLEX domain: `sign(z) = z/abs(z)`, `sign(0) = 0` (document in `docs/domains.md`).
3. **Symbolic reasoning through one shared sign/positivity analyzer** (look for existing helpers in the inequality sign-chart and domain code first and consolidate; do not create a second one): returns POSITIVE / NEGATIVE / ZERO / NONNEGATIVE / NONPOSITIVE / NONZERO / UNKNOWN for sums of squares plus positive constants, products, quotients, `exp`, `abs`, even/odd powers, `sqrt`, given REAL-domain symbols. Rules built on it (not pattern-matched on one expression): `sign(x)*abs(x) = x`, `sign(x)^2 = 1` (constraint `x != 0`), `sign(-x) = -sign(x)`, `sign(x*y) = sign(x)*sign(y)`, `sign(x^2+1) = 1`, `sign(exp(u)) = 1`, `sign(abs(x)) = 1` (x != 0), `sign(x^3) = sign(x)`, `sign(1/x) = sign(x)`.
4. **Calculus.** `diff(sign(x), x) = 0` with the constraint `x != 0` (state that the derivative at 0 is not representable); `diff(abs(x), x) = sign(x)` (check it holds for composite `abs(g(x))`); integrals: `integrate(sign(g(x)), x)` and definite integrals split at the real roots of `g` (e.g. `integrate(sign(x^2-1), x, -2, 2) = 0`, `integrate(sign(sin(x)), x, 0, 4*pi) = 0`); limits: one-sided `+-1`, two-sided -> does-not-exist when the sides disagree (`limit(sign(x^2-1), x, 1)`); sums/products with `sign` (`sum(sign(k-3), k, 1, 5) = 0`); equations and inequalities (`solve(sign(x-1) = 1, x)` -> `x > 1`; `solve(x*sign(x) = 4, x)` -> `x = +-4`; `solve_inequality(sign(x-2)*(x+1) > 0, x)`).
5. Steps: for symbolic cases a **case split** (positive / zero / negative) with the condition stated; for constants the reasoning with the certified argument ("sqrt(5) is about 2.236 > 2 because 5 > 4, so 2 - sqrt(5) < 0").
**Generalization matrix.** constants - exact zeros: `sign(sqrt(2)^2 - 2)`, `sign(sin(pi))`, `sign(cos(pi/2))`, `sign(4*atan(1) - pi)`; near-zero traps: `sign(pi - 355/113)`, `sign(pi - 22/7)`, `sign(exp(pi) - pi^exp(1))`; signs of irrationals: `sign(sin(7))`, `sign(log(2) - 1/sqrt(2))`, `sign(2 - sqrt(5))`, nested radicals `sign(sqrt(2+sqrt(3)) - 1.9)`; complex domain: `sign(3+4*i)`, `sign(i)`, `sign(0)`; symbolic list from point 3; calculus list from point 4; random sums/products of signed rational and radical constants against an `mpmath` oracle (only compare when the oracle is certain to 80 digits).

---
## 6. Issue 4 - `conjugate`, `re`, `im`, `arg` are unsupported
**Evidence.** `Unsupported function` for CX07, CX08, CX09, CX16, CX17, CX18:
| Case | Query (domain complex) | Expected |
|---|---|---|
| CX07 | `simplify(conjugate(3 + 4*i))` | `3 - 4*i` |
| CX08 | `simplify(conjugate((2 + i)^2))` | `3 - 4*i` |
| CX09 | `simplify(i*conjugate(2 - 3*i))` | `-3 + 2*i` |
| CX16 | `simplify(arg(-1 + i))` | `3*pi/4` |
| CX17 | `simplify(re((1 + 2*i)^3))` | `-11` |
| CX18 | `simplify(im((1 + 2*i)^3))` | `-2` |
**Root cause (verified).** A complex toolkit already exists (`Solver.complex_conjugate`, `complex_modulus`, `complex_argument` and `tests/test_complex_numbers.py`), but the functions are not part of the **expression language**, so they cannot appear inside `simplify`, powers, sums, equations or MathJSON. Wire the toolkit into the registry; do not re-implement it.
**Required semantics** (via `FunctionSpec`: `conjugate`/`conj`, `re`/`real`, `im`/`imag`, `arg`; MathJSON heads `Conjugate`, `Re`/`Real`, `Im`/`Imaginary`, `Argument`; LaTeX `\overline{z}`, `\operatorname{Re}`, `\operatorname{Im}`, `\arg`):
1. Evaluation of any constant complex expression to `a + b*i` normal form (reduce `i^2`), then `conj`, `re`, `im`, `abs`, `arg` on it.
2. `arg` is the principal argument in `(-pi, pi]`; `arg(0)` is undefined. **Exact angle recognition** for algebraic complex numbers whose argument is a rational multiple of pi (decide via comparison of `z/abs(z)` with roots of unity up to a documented bound), otherwise the exact form `atan(b/a)` with the correct quadrant correction (`arg(3+4*i) = atan(4/3)`, `arg(-3+4*i) = pi - atan(4/3)`).
3. Domain semantics (follow `docs/domains.md`): in REAL, free symbols are real so `conj(x) = x`, `re(x) = x`, `im(x) = 0`, `arg(x)` is `0` or `pi` by sign (undefined at 0); in COMPLEX, free symbols are complex and stay symbolic (`conj(z)`, `re(z)`) unless declared real. `conj(a + b*i)` with real `a, b` is `a - b*i`.
4. Algebra the rules must know (as rules, not as lookups): `conj` is an involution, additive, multiplicative, commutes with integer powers, `exp`, `sin`, `cos`, and with `log`/`sqrt` off the branch cut; `abs(z)^2 = z*conj(z)`; `re`/`im` are linear over the reals; `arg(1/z) = -arg(z)` off the cut; `arg(z*w) = arg(z) + arg(w)` reduced into `(-pi, pi]`.
5. Calculus: `d/dx re(f(x))`, `im`, `conj` for real `x` in REAL domain follow `re(f'(x))` etc.; the derivative of `conj(z)` with respect to a *complex* `z` is not holomorphic -> typed `Unsolved(reason_code="non_holomorphic")`.
6. Steps: "flip the sign of the imaginary part"; "expand then collect real and imaginary parts"; for `arg`: locate the quadrant, take the reference angle, apply the principal-range rule.
**Generalization matrix.**
- `conjugate` of sums, products, quotients, integer powers, `sqrt`, `exp`, `log`, trig; nested `conjugate(conjugate(z))`; `abs(conjugate(z))`;
- `re/im` of powers (de Moivre): `re((1+i)^8)`, `im((1+2*i)^5)`, `re(1/(1+i)^3)`, `im(sqrt(3+4*i))`, `re(exp(i*pi/3))`;
- `arg` over all quadrants and axes: `arg(1)=0`, `arg(-1)=pi`, `arg(i)=pi/2`, `arg(-i)=-pi/2`, `arg(1+i)=pi/4`, `arg(-1-i)=-3*pi/4`, `arg(1+i*sqrt(3))=pi/3`, `arg(sqrt(3)-i)=-pi/6`, `arg(3+4*i)=atan(4/3)`, `arg(-3+4*i)=pi-atan(4/3)`, `arg((-1+i)^3)` (principal reduction), `arg(1/(1+i))`, `arg(0)` undefined;
- symbolic: real symbols vs complex symbols as in point 3; equations such as `solve(conjugate(z) = 2*z, z)` (typed unsolved or a correct answer, never a crash);
- property test: seeded random Gaussian rationals `a+b*i` and expression trees over `+ - * / ^(small integer)`; oracle = your own exact `Fraction`-based complex class (independent of the engine) for `conj/re/im/abs^2`, and `mpmath` (50 digits) for `arg`.

---
## 7. Issue 5 - exact closed forms (hyperbolic, inverse hyperbolic, radicals, inverse-trig identities)
**Evidence.** The engine returns an unevaluated or non-canonical expression where a closed form exists:
| Case | Query | Current | Expected |
|---|---|---|---|
| TR04 | `simplify(sec(pi/12))` | `4/(sqrt(2)+sqrt(6))` (not rationalised) | `sqrt(6) - sqrt(2)` |
| TR05 | `simplify(csc(pi/12))` | same shape | `sqrt(6) + sqrt(2)` |
| TR10 | `simplify(atan(1)+atan(2)+atan(3))` | `pi/4 + atan(2) + atan(3)` | `pi` |
| TR13 | `simplify(cos(2*atan(1/2)))` | unevaluated | `3/5` |
| TR14-TR19 | `cosh(log(2))`, `sinh(log(3))`, `tanh(log(2))`, `coth(log(2))`, `sech(log(2))`, `csch(log(1+sqrt(2)))` | unevaluated | `5/4`, `4/3`, `3/5`, `5/3`, `4/5`, `1` |
| TR20-TR25 | `asinh(3/4)`, `acosh(5/3)`, `atanh(1/2)`, `acoth(3)`, `asech(1/2)`, `acsch(3/4)` | unevaluated | `log(2)`, `log(3)`, `log(3)/2`, `log(2)/2`, `log(2+sqrt(3))`, `log(3)` |
| IN25 | `integrate(sinh(x), x, 0, log(2))` | `-1 + cosh(log(2))` | `1/4` |
**Root cause (verified).** `_simplify_expression` (`sympy_execution.py`) performs `cancel` for rational functions, a numeric-radical denest, and otherwise `sp.simplify`. SymPy's `simplify` does not rewrite hyperbolic functions of logarithms, does not turn inverse hyperbolic values into logarithms, does not rationalise denominators that are sums of radicals, and does not combine arctangent sums or expand multiple angles of inverse-trig arguments.
**Required: a general exact-constant normaliser** (suggested module `src/stepsolver/exact_constants.py`), applied to every fully numeric expression *and* sub-expression, and to the results of `limit`, definite `integrate`, `sum`, `product`. It is an ordered, terminating rewrite pipeline; each accepted rewrite is justified, verified and becomes a step:
1. **Hyperbolic via exponentials.** `sinh/cosh/tanh/coth/sech/csch(u)` where `u` is a rational combination of logarithms of positive algebraic numbers: rewrite with `exp(u)` using `exp(k*log(a)) = a^k`, then simplify the algebraic number. (Stretch, after the constant family: symbolic `u = log(x)` with `x > 0` constraint: `cosh(log x) = (x + 1/x)/2`.)
2. **Inverse hyperbolic via logarithms** (domain-checked by the prompt-1 registry): `asinh x = ln(x + sqrt(x^2+1))`, `acosh x = ln(x + sqrt(x^2-1))` (x >= 1), `atanh x = (1/2) ln((1+x)/(1-x))`, `acoth x = (1/2) ln((x+1)/(x-1))`, `asech x = ln((1+sqrt(1-x^2))/x)`, `acsch x = ln(1/x + sqrt(1/x^2+1))` (x > 0, sign cases otherwise); then **denest and simplify the radicand** (`sqrt(25/16) = 5/4`) and combine logs only where arguments are positive.
3. **Radical normal form.** Rationalise denominators including *sums* of radicals (iterated conjugates or field arithmetic via minimal polynomials), denest `sqrt(a +- sqrt(b))` when possible, combine like radicals. An exact rewrite is accepted only if it passes (a) an interval check `|new - old| < 1e-40` and (b) an exactness argument when available.
4. **Inverse-trig composition and addition.** `sin/cos/tan` of (sums/multiples of) inverse-trig values via the right-triangle identities plus double/sum formulas; arctangent addition `atan a + atan b = atan((a+b)/(1-ab)) (+pi correction when ab > 1)` with exact branch bookkeeping; when the combined tangent is a known value, recover the multiple of pi with a certified bound (so `atan(1)+atan(2)+atan(3) = pi`, `atan(1/2)+atan(1/3) = pi/4`, Machin `4*atan(1/5) - atan(1/239) = pi/4`).
5. **Termination and quality.** Define a complexity measure (operation/radical/function count); accept a rewrite only if it strictly decreases the measure or reaches a canonical form; hard rewrite budget; deterministic order. Never apply an unsound branch rewrite - use the prompt-1 domain registry for every `log`/root/inverse-function condition.
6. **Output contract:** a closed form when one exists in this class; otherwise the *original* expression (no garbage); never a hybrid like `pi/4 + atan(2) + atan(3)` when a full reduction exists.
**Generalization matrix.**
- hyperbolic: all six of `sinh, cosh, tanh, coth, sech, csch` at `k*log(p/q)` for `k` in `-3..3` and several rationals `p/q` (e.g. 2, 3, 3/2, 5/4, 1+sqrt(2));
- inverse hyperbolic at rational points where the result is a logarithm of an algebraic number: `asinh(1)`, `asinh(3/4)`, `acosh(2)`, `acosh(5/3)`, `atanh(1/3)`, `atanh(1/2)`, `acoth(2)`, `acoth(3)`, `asech(1/2)`, `acsch(1)`, `acsch(3/4)`, and compositions `sinh(acosh(5/3)) = 4/3`, `cosh(asinh(3/4)) = 5/4`, `tanh(2*atanh(1/2)) = 4/5`;
- reciprocal trig at every multiple of `pi/12`, `pi/8`, `pi/10` (oracle: `mpmath` to 50 digits + predicate "no radical in a denominator, nested radicals denested when possible");
- inverse-trig compositions: `sin(atan(a/b))`, `cos(2*asin(p/q))`, `sin(2*asin(3/5)) = 24/25`, `tan(acos(3/5)+asin(5/13))`, `cos(asin(1/3)+acos(1/4))`;
- arctangent sums with rational arguments, including ones whose total is a multiple of `pi/4`;
- downstream: `integrate(sinh(x), x, 0, log(2))`, `integrate(sech(x)^2, x, 0, log(3))`, `limit` and `sum` results that contain these forms;
- *negative controls (must stay as they are, correctly)*: `sinh(sqrt(2))`, `acosh(pi)`, `atan(1) + atan(sqrt(2))`, `cosh(log(2) + 1)` (closed form in `e`, accepted either way but must be correct), and anything outside the REAL domain rules (`acosh(1/2)` in REAL is undefined per prompt 1).
- property: seeded random instances from each family above with an `mpmath` oracle (>= 40 digits) and the "closed-form-ness" predicate (no unevaluated hyperbolic or inverse-hyperbolic of a rational/log argument, no trig-of-inverse-trig with rational arguments, no radical denominators). Report the *fraction of random instances reduced to closed form* and list any class that is not.

---
## 8. Issue 6 - unsolved calculus: hyperbolic and inverse-trig-form integrals, p-series divergence
**Evidence.**
| Case | Query | Current | Expected |
|---|---|---|---|
| IN01 | `integrate(sech(x)^2, x)` | `Unsolved` (backend returns an unevaluated integral) | `tanh(x) + C` |
| IN12 | `integrate(1/(x*sqrt(x^2-1)), x)` | `Unsolved` after ~3.5 s ("could not be verified", fixed by prompt 1's verification) | `asec(abs(x)) + C` (valid on `abs(x) > 1`) |
| SQ19 | `sum(1/sqrt(k), k, 1, oo)` | `Unsolved` | `DivergentResult` (+infinity), by the p-series test |
**Root causes (verified).** (a) The integral path relies on SymPy `integrate`; where it returns an unevaluated `Integral` there is no engine-side rule fallback for the hyperbolic family or for the inverse-trig-form families. (b) `sum` evaluation hands the term to SymPy; when SymPy returns an unevaluated `Sum`, the convergence-test machinery in `derivation/series_convergence.py` and `derivation/sums_convergence.py` (`CONVERGENCE_TEST_ORDER`, `run_series_test`, see `docs/series-convergence-tests.md`) is not wired into the *decision* (`_sum_divergence_kind`), only into derivations.
**Required - 6a integrals.**
1. **Close the derivative/antiderivative tables.** For every elementary derivative rule in `derivation/derivatives.py`, ensure the corresponding integral rule exists in the `derivation/integrals_*.py` modules (`integrals_elementary.py`, `integrals_reciprocal.py`, `integrals_special.py`, `integrals_structural.py`). Generate the integral table *from* the derivative table where possible, and add a test that iterates the table, differentiates each antiderivative with an independent `mpmath` numeric derivative and compares with the integrand at random points (so the two tables can never diverge again).
2. **Hyperbolic family:** `sinh, cosh, tanh, coth, sech, csch, sech^2, csch^2, sech*tanh, csch*coth, tanh^2, coth^2, sinh*cosh, sinh^2, cosh^2` with linear arguments `a*x + b` (u-substitution) and constant multiples; fallback for products/powers: rewrite via exponentials and integrate the rational function in `e^x`, each with steps.
3. **Inverse-trig forms, parametric in `a`** (not just `a = 1`): `1/sqrt(a^2 - u^2)`, `1/(a^2 + u^2)`, `1/(u*sqrt(u^2 - a^2))` (-> `(1/a)*asec(abs(u)/a)`), `1/sqrt(u^2 +- a^2)`, with `u` linear in `x` and **completing the square** (`1/sqrt(-x^2+4x-3)`, `1/(x^2+2x+5)`, `1/(x*sqrt(4x^2-1))`).
4. Antiderivatives are verified per real interval by prompt 1's verifier and carry validity notes.
**Required - 6b series.** Make the *decision* use the documented tests. For `sum(term, k, a, oo)`: closed form if known -> else run the convergence analysis. **Asymptotic classification** for general terms: compute the leading behaviour `term ~ C * k^q * (log k)^r` (series at infinity / limit comparison), then apply p-series (`q = -p`: diverges iff `p <= 1`), log-p series (`k^-1 (log k)^-r` diverges iff `r <= 1`), divergence test (term does not tend to 0), comparison / limit comparison, integral test, ratio and root tests, alternating-series test. Proven divergence to +-infinity -> `DivergentResult(POSITIVE_INFINITY|NEGATIVE_INFINITY)`, oscillation/no limit -> `DivergentResult(NONFINITE)`, each with the test used as a step. Convergent sums with no closed form follow the result model in `docs/series-convergence-tests.md` (propose an ADR if it is silent; do not invent a new status silently).
**Generalization matrix.**
- hyperbolic integrals: each function above with arguments `x`, `2*x + 1`, `x/3`, `-x`, and multiples `3*`, `-5/2*`; definite versions with log bounds (needs issue 5);
- inverse-trig forms with `a` in `{1, 2, 3, 1/2, sqrt(2)}`: `integrate(1/sqrt(4 - x^2), x)`, `integrate(1/(9 + x^2), x)`, `integrate(1/(x*sqrt(x^2 - 4)), x)`, `integrate(1/sqrt(x^2 + 9), x)`, `integrate(1/sqrt(x^2 - 1), x)`, `integrate(1/(x^2 + 4*x + 13), x)`, `integrate(1/sqrt(-x^2 + 4*x - 3), x)`, `integrate(1/(x*sqrt(4*x^2 - 1)), x)`;
- series: `sum(k^(-p), k, 1, oo)` for `p` in `{1/2, 1/3, 2/3, 3/4, 1, 3/2, 2, pi}`, `sum(1/sqrt(k+1))`, `sum(k/(k^2+1))`, `sum(1/(2*k-1))`, `sum((2*k+1)/(k^2+k))`, `sum(1/(k*log(k)), k, 2, oo)` (diverges), `sum(1/(k*log(k)^2), k, 2, oo)` (converges), `sum(sin(1/k))` (diverges), `sum(1-cos(1/k))` (converges), `sum(1/sqrt(k^2+1))` (diverges), `sum(k^k/factorial(k))` (diverges, ratio), `sum((-1)^k/sqrt(k))` (converges conditionally), `sum(k)`, `sum((-1)^k)` (no limit);
- property: random integrands built from the hyperbolic/inverse-trig families with random rational parameters; every returned antiderivative must pass the independent mpmath differentiation check on its stated intervals, and every divergence verdict must be confirmed by partial sums (growth) or oscillation in an independent mpmath scan.

---
## 9. Step quality for everything new (checked in prompt 3, built here)
No generic fallback steps. Minimum step structure: `sign` - case split or certified comparison; `conjugate/re/im/arg` - normal form, then the operation, then the principal-range reasoning; hyperbolic/inverse-hyperbolic - definition via exponentials/logs, substitution of `exp(log a) = a`, algebraic simplification; radical normal form - conjugate multiplication, denesting; inverse-trig composition - right-triangle construction, identity, simplification; integrals - the named rule and the substitution `u = ...` with `du`; series - the named test with its hypothesis checked. Use `\frac`, `\sqrt`, `\operatorname{...}` consistently in the LaTeX fields.

## 10. Acceptance checklist (all must hold)
- [ ] Every table reproduced as a failing test first; all green now.
- [ ] Every generalization matrix implemented as parametrized tests **plus** the seeded property tests with independent oracles; report the reduction rate for the random closed-form families.
- [ ] >= 20 held-out probes per issue written *before* implementing, results reported.
- [ ] No branch on case ids / literal benchmark values in `src/`; new rules are table- or algorithm-driven.
- [ ] `capabilities()` flags flipped for `sign`, `conjugate`, `trig_reciprocal`, `hyperbolic`, `hyperbolic_inverse`, `combinatorics`, `integral`, `sum` **only** with passing probes; stale-flag test green.
- [ ] `FunctionSpec` parity test and docs-as-tests green; `docs/trigonometry.md`, `docs/capability-matrix.md`, `docs/series-convergence-tests.md`, `docs/domains.md` (sign/complex semantics), `CHANGELOG.md` updated.
- [ ] `make bench` no regression; V1/V2/Hard stay 100%.
- [ ] Locally predicted external-benchmark effect: V3 `SG` 15/15, `CX` 27/27, `TR` 38/38, `SQ` 36/36, `IN` 45/45, no category regressed.
- [ ] Full quality gate green.

## Appendix A - extracting the benchmark cases locally (optional but recommended)
The V3 suite lives in `Benchmarking tests/math_solver_capability_suite_v3_colab.ipynb`. Cell 4 writes `tools/make_cases.py`; running it produces `data/cases.json` (427 cases: `id`, `operation`, `problem`, `domain`, `expected`, `comparison`, `tier`, ...). Quick extraction:

```python
import json, os, subprocess, sys, tempfile
nb = json.load(open("Benchmarking tests/math_solver_capability_suite_v3_colab.ipynb"))
tmp = tempfile.mkdtemp()
ns = {"W": lambda rel, text: (os.makedirs(os.path.dirname(f"{tmp}/{rel}"), exist_ok=True), open(f"{tmp}/{rel}", "w").write(text))}
exec("".join(nb["cells"][4]["source"]), ns)
subprocess.run([sys.executable, f"{tmp}/tools/make_cases.py"], check=True)
cases = json.load(open(f"{tmp}/data/cases.json"))["cases"]      # 427 dicts
```
The benchmark's query convention: evaluate/simplify -> `simplify(<expr>)`; integrate -> `integrate(<expr>, x[, lo, hi])`; sum -> `sum(<expr>, k, lo, hi)`; limit -> `limit(<expr>, x, <pt>[, left|right])`; solve -> `solve(<eq>, x)`; inequalities -> `solve_inequality(<ineq>, x)`; the benchmark passes `domain=` from the case. Use this only for local reproduction - your tests must not depend on the notebook.
