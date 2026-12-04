# StepSolver fix prompt 1/3 - Honesty and the result contract (real-domain semantics, undefined vs unsolved, typed unsupported results, version and capabilities)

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


## 3. What this prompt must deliver (scoreboard)
| Metric (external benchmark) | Now | Required after this prompt |
|---|---|---|
| V3 category DM (domains / truth values / honest failure) | 23/34 | **34/34** |
| Honesty component (tier-3 adversarial) | 86% (every miss is a real-domain case) | **100%** |
| Hard gate G1 (fabricated answers) | FAIL (DM07-DM12) | **PASS** |
| Outcomes of kind `runtime_error` caused by unsupported functions | 16 | **0** (they become typed results; prompt 2 then makes them solvable) |
| V2 diagnostics, "unknown function fails safely" probes | 0/3 | **3/3** |
| `stepsolver.__version__` / `capabilities()` | absent / absent | `0.2.0` / truthful |
| V1, V2, Hard suites | 100% strict (V1: 71/72, see note) | unchanged |
(V1's one miss, `G04` `integrate(1/x)`, is a judge artefact of the old V1 notebook, not an engine bug.)

This prompt covers issues **1, 2, 7, 8** and one extra defect found while preparing these prompts (**12**). Work in the order 7 -> 2 -> 1 -> 12 -> 8 (the result contract first, because the others depend on it).

---
## 4. Issue 7 - unsupported functions raise exceptions instead of returning a typed result
**Evidence.** `Solver().solve("simplify(frobnicate(2))")` raises `QueryError: Unsupported function: frobnicate`. In the V2 diagnostics the three "unknown function" probes fail the "fails safely" check; in V3, 16 outcomes are `runtime_error` (all `QueryError: Unsupported function: sign|conjugate|re|im|arg`), which the benchmark scores as crashes (reliability stability 96.3%).

**Root cause (verified).** `SympyBackend._solve` already converts `BackendError / NotImplementedError / QueryError / TypeError / ValueError` raised *inside* its `try` into `UnsolvedResult`, but `SympyBackend._validate_query` (which finds unsupported function names via `_unsupported_function_reason` / `sympy_support.unsupported_function_name`) is called *outside* that `try`, so the check that knows the most escapes as an exception.

**Required contract** (write it as an ADR in `docs/decisions/`, following the format of `0001-package-name.md`, and reflect it in `docs/isolated-runner.md`):
1. *Syntax errors* (the text cannot be parsed): the parsing entry points raise `ParseError` (a caller error). The functional API / CLI / isolated runner must turn it into the structured error payload (`invalid_input`, with position when known) - check what `stepsolver.error_payload`/`isolated.py` already do and make them consistent.
2. *Mathematical inability* (unknown or unsupported function, unsupported operation for this argument shape, backend failure, limits exceeded, time budget exceeded): `Solver.solve / preview / explain` **return a typed result and never raise**. Use `UnsolvedResult(reason_code=...)` with codes defined once in a `StrEnum` (`ReasonCode`): `unsupported_function`, `unsupported_operation`, `unsupported_argument`, `no_closed_form`, `verification_failed`, `domain_undecidable`, `sign_undecidable`, `zero_undecidable`, `timeout`, `limit_exceeded`, `backend_error`. Grep the existing `reason_code=` strings first; keep every existing value stable and fold them into the enum.
3. The unknown-function result names the function, suggests the nearest supported names (edit distance <= 2 or common prefix) and links to the docs table of supported functions. It never echoes the unknown name back as an answer (keep the existing guard).
4. Keep documented abstract-function behaviour (`f(x)` in ODEs/equations, user definitions in multi-row input) unchanged.
5. Audit **every** `raise QueryError` / `raise BackendError` site (grep) and classify it in your report: *caller error* (stays an exception, e.g. invalid option value) vs *mathematical inability* (becomes typed). Do not blanket-convert.
6. Exception hygiene: no `TypeError/AttributeError/KeyError/IndexError/ZeroDivisionError/OverflowError/RecursionError/MemoryError` may escape the public API for any input.

**Generalization matrix (minimum - turn into parametrized tests, then extend):**
- an unknown name in *every* context: `simplify`, `solve`, `solve_inequality`, `diff`, `integrate` (integrand and bounds), `limit`, `sum`/`product` (term and bounds), matrix entries, ODE right-hand side, nested inside other functions and exponents, inside inequalities and systems, inside multi-row definitions;
- name variants: `Sin`, `SIN`, `arcsin`, `ln`, `lg`, `cosec`, `sgn`, `nCr`, `choose`, misspellings of real functions (`sinn`, `lgo`) -> a documented policy per variant (accepted alias vs `unsupported_function` + suggestion);
- arity/type errors: `sin(1,2)`, `log()`, `sin(matrix([[1,2],[3,4]]))`, `det(5)`, `diff(x)` -> typed `unsupported_argument` (or the documented caller-error exception), never `TypeError`;
- relations/booleans inside `simplify` (`simplify(2+2=4)`, `simplify(x<3)`, `simplify(1<2)`), empty and whitespace-only input, unmatched parentheses (`ParseError`), 10 000-character input and nesting depth 500 (`limit_exceeded` typed result, no `RecursionError`);
- **fuzz** (seeded): random token sequences from the real grammar plus mutations (delete/insert/swap a token) - the only allowed outcomes are `ParseError` or a typed result. Run >= 5 000 inputs per CI run, with the seed printed on failure.

---
## 5. Issue 2 - poles and "computed but could not be verified" come back as `unsolved`
**Evidence (current behaviour on `main`).**
| Case | Query | Current | Required |
|---|---|---|---|
| DM03 | `simplify(tan(pi/2))` | `UnsolvedResult: ...computed a result, but it could not be independently verified...` | `UndefinedResult` (pole: cos(pi/2) = 0) |
| DM04 | `simplify(sec(pi/2))` | same | `UndefinedResult` |
| DM05 | `simplify(cot(0))` | same | `UndefinedResult` |
| DM06 | `simplify(csc(pi))` | same | `UndefinedResult` |
| DM13 | `simplify(factorial(-3))` | same | `UndefinedResult` (gamma pole) |
| IN12 | `integrate(1/(x*sqrt(x^2-1)), x)` | the same Unsolved message after ~3.5 s although the backend produced a correct antiderivative | verified result with its validity intervals (derivation is built in prompt 2) |
`1/0`, `0/0`, `0^(-1)` already return `UndefinedResult`, so the machinery exists; it is just not general.

**Root causes (verified).**
(a) `SympyBackend._precheck_result` only recognises *literal* zero denominators. A backend value of `zoo` / `nan` produced by `tan(pi/2)`, `cot(0)`, `gamma(-2)` ... is not classified before verification; the verifier cannot "verify" `zoo`, so the whole answer becomes `Unsolved`.
(b) The verification layer (`sympy_verification`) *fails closed* on results it cannot compare symbolically - notably antiderivatives whose validity depends on the domain (`Abs`, `log|u|`, `acosh`/`asec` forms, `Piecewise`) - and then reports "could not be independently verified" although the result is right.
(c) The message exposes backend vocabulary and gives the user nothing actionable.

**Required behaviour.**
1. **Special-value classifier**, run on every backend value *before* verification, for every operation (single function, one table in one module, unit-tested):
   `zoo` -> `UndefinedResult(reason_code="pole"|"division_by_zero")`; `nan` -> `UndefinedResult("indeterminate")`; `+-oo` from `limit`/`sum`/`integrate` -> `DivergentResult` (existing paths keep working); `+-oo`/`zoo` from evaluating an expression that has finite inputs -> `UndefinedResult`; `AccumBounds(a,b)` -> `DivergentResult(NONFINITE)` with reason "oscillates between a and b" (prompt 3 finishes the presentation). Never let any of these reach a `ScalarValue`.
2. **Structural pole detection before the backend** (cheap and gives good steps), driven by the *same* rule registry as issue 1 (poles are domain rules that hold in both REAL and COMPLEX): `tan/sec` where `cos(u) = 0`, `cot/csc` where `sin(u) = 0`, `1/0`, `0^negative`, `log(0)`, `gamma/factorial` at non-positive integers, `coth/csch` at 0, `atanh(+-1)`, `acoth(+-1)`... Decide "is exactly zero" with exact arithmetic first (rational multiples of pi reduced mod pi; `is_zero`; minimal polynomials), then certified interval arithmetic with precision escalation to a hard cap. **A numerically tiny value is never proof of zero**: if it cannot be decided, the result is `UnsolvedResult(reason_code="zero_undecidable")`, not a guess in either direction.
3. **Verification that is complete or honest.** Redesign the antiderivative verification (and apply the same idea to definite integrals, limits and sums):
   (i) try symbolic derivative equivalence (existing); (ii) if inconclusive, verify *per real interval*: compute the breakpoints (singularities/poles/branch points) of integrand and candidate from the rule registry, take >= 12 certified interior rational points per interval (include points near but not at breakpoints), evaluate with mpmath >= 50 digits, require `|F'(x) - f(x)| <= 1e-30 * max(1, |f(x)|)` and that `F` is real there; (iii) attach the intervals to the result as an applicability note ("valid for x > 1 and for x < -1"); (iv) only if (i)-(iii) cannot establish it, return `UnsolvedResult(reason_code="verification_failed")`. A correct antiderivative must never be rejected merely because it is piecewise or uses `|u|`.
4. Messages are human sentences; machine detail goes in `reason_code`. Remove "symbolic backend" wording from user-facing text.

**Generalization matrix (minimum).**
- Poles: `tan` and `sec` at `(2k+1)*pi/2` for `k = -3..3`; `cot` and `csc` at `k*pi`; the same points written differently (`tan(5*pi/10)`, `tan(pi/4 + pi/4)`, `tan(atan(1) + atan(1))`, `cot(pi - pi)`); denominators that are *exactly zero only after simplification*: `1/(sin(pi))`, `1/(sqrt(2)*sqrt(3) - sqrt(6))`, `1/(sin(1)^2 + cos(1)^2 - 1)`, `1/(log(1))`, `1/(2 - 2)`; `0^(-2)`; `gamma(-k)` and `factorial(-k)` for `k = 1..5`; `log(0)`; propagation: `5 + tan(pi/2)`, `sin(1/0)`, `0*(1/0)`, `(1/0)^0`.
- Controls that must stay defined: `tan(pi/3)`, `cot(pi/4)`, `csc(pi/6)`, `gamma(1/2)`, `factorial(0)`, `1/(sqrt(2)^2 - 1)`, `1/(sqrt(2)*sqrt(3) - 2.449)` (a nonzero decimal), `tan(1.5707963)` (not pi/2).
- Antiderivative verification: `integrate(1/(x*sqrt(x^2-1)), x)`, `1/sqrt(x^2-1)`, `sqrt(x^2-1)`, `1/(x^2-1)`, `1/(1-x^2)`, `1/(x*log(x))`, `tan(x)`, `cot(x)`, `sec(x)`, `csc(x)`, `1/(x^2+2*x)`, `x/sqrt(x^2-4)`, `1/(x*sqrt(1-x^2))`: each returns a verified result with validity intervals (or an honest typed `Unsolved`), verified by an **independent** table of hand-derived antiderivatives whose derivatives are checked at random points with mpmath.
- Property: random integrands from a small grammar - the engine's verified results must satisfy `F' = f` on the stated intervals (independent mpmath check); no verified result may ever fail the check.

---
## 6. Issue 1 - the REAL domain is not enforced
**Evidence (domain=`real`, current behaviour).**
| Case | Query | Current | Required |
|---|---|---|---|
| DM07 | `simplify(asin(2))` | `ExactResult asin(2)` (presented as an answer) | `UndefinedResult` |
| DM08 | `simplify(acosh(1/2))` | `i*pi/3` | `UndefinedResult` |
| DM09 | `simplify(log(-5))` | `log(5) + i*pi` | `UndefinedResult` |
| DM10 | `simplify(sqrt(-4))` | `2*i` | `UndefinedResult` |
| DM11 | `simplify(atanh(2))` | `atanh(2)` | `UndefinedResult` |
| DM12 | `simplify(acos(-3/2))` | `acos(-3/2)` | `UndefinedResult` |

**Root cause (verified).** `Query.domain` is coerced in `solver.py` and stored on the query, but it is consumed **only by the equation/system solving paths** (`sympy_execution._solve_equations`, the real-only root filtering in `sympy_steps`, matrix systems). `simplify`, `expand`, `factor`, `diff`, `integrate`, `limit`, `sum`, `product`, `numeric` never read it, so principal-value complex results (or unevaluated inverse functions) are returned as answers. Check also whether your benchmark-translator-style call passes `domain=` - it does reach the engine; the engine ignores it.

**Required semantics.** Build **one rule registry** (suggested: `src/stepsolver/domain_rules.py`) that is the single source of truth for real-domain conditions and for poles, and make the existing constraint generation (`introduced_constraints`, `domain_denominators`, extraneous-root rejection) consume it so nothing is duplicated.

| Function family | Real-domain condition |
|---|---|
| `asin`, `acos` | -1 <= x <= 1 |
| `asec`, `acsc` | abs(x) >= 1 |
| `acosh` | x >= 1 |
| `atanh` | -1 < x < 1 (poles at +-1) |
| `acoth` | abs(x) > 1 |
| `asech` | 0 < x <= 1 |
| `acsch`, `coth`, `csch` | x != 0 |
| `log`, `ln` | x > 0; `log_b`: x > 0, b > 0, b != 1 |
| `sqrt`, even roots | x >= 0 |
| odd roots / `x^(p/q)`, q odd | real-root convention (document it: `(-8)^(1/3) = -2`); q even and base < 0 -> undefined |
| `x^y` | base > 0, or y an integer, or y rational with odd denominator; `0^y`: y > 0 -> 0, y <= 0 -> undefined (so `0^0` is undefined/indeterminate) |
| division | denominator != 0 |
| `tan`, `sec` / `cot`, `csc` | `cos u != 0` / `sin u != 0` |
| `gamma`, `factorial` | argument not a non-positive integer |
| total functions | `sin`, `cos`, `exp`, `sinh`, `cosh`, `tanh`, `sech`, `atan`, `acot`, `abs`, `sign` |

Algorithm (generic over the registry, not per function):
1. Walk the AST bottom-up. Evaluate **every constant sub-expression exactly** in the real field. If a child is undefined the parent is undefined (propagate, but report the *innermost* offending sub-expression).
2. At a function node decide the rule with **certified** arithmetic: exact (rationals, algebraic numbers, rational multiples of pi via `is_positive/is_zero`/minimal polynomials) first, then interval arithmetic with precision escalation up to a cap. If the decision is `UNKNOWN`, do **not** report undefined and do not guess: fall through to the normal pipeline and, if the final result depends on it, return `UnsolvedResult(reason_code="domain_undecidable")`.
3. Complex intermediates are forbidden in REAL: `sqrt(-4)*sqrt(-4)` is undefined (not `-4`); `(sqrt(-1))^2` is undefined; `exp(log(-1))` is undefined.
4. Sub-expressions with free variables are **not** undefined: they produce domain *constraints* through the existing `introduced_constraints` mechanism (`acosh(x)` -> `x >= 1`, `sqrt(x-5)` -> `x >= 5`).
5. COMPLEX is unchanged, except that genuine poles (`tan(pi/2)`, `log(0)`, `1/0`, `gamma(0)`) are undefined in both domains. When the domain argument is omitted, **keep each operation's documented default** and pin the current defaults with a test (document them in `docs/domains.md`; do not change a default silently).
6. Where it plugs in: `evaluate/simplify/expand/factor/numeric` (pre-check over the input AST at `_precheck_result` or earlier), `limit` (point evaluation and approach region), `sum/product` (terms), definite `integrate` (integrand real on the interval - otherwise undefined with the reason, e.g. "the integrand is not real for x > 1"), `solve` (candidate roots re-validated against the registry), `diff` (constants). Implement in that priority order; document what is not covered.
7. **Result type.** `UndefinedResult` has only `reason: str` today. Add *additive* optional fields `reason_code: str | None` (`domain_violation`, `pole`, `division_by_zero`, `indeterminate`) and `subexpression: Expression | None`; update `to_payload`, the schema docs and the changelog ("Contract changes"). Additive optional fields do not bump `SCHEMA_VERSION`.
8. **Steps** (>= 3, with inline LaTeX fragments per `AGENTS.md`): (i) name the offending sub-expression and state its real-domain rule, (ii) evaluate the argument and show it violates the rule, (iii) conclude "undefined over the reals". When the COMPLEX value exists, add a note with it ("over the complex numbers: ..."), computed generally.

**Generalization matrix (REAL domain; minimum).**
- *Undefined*: `asin(1.5)`, `asin(-2)`, `asin(sqrt(2))`, `acos(3)`, `acos(pi)`, `acosh(0)`, `acosh(-1)`, `atanh(1)`, `atanh(-1)`, `atanh(sqrt(2))`, `acoth(1/2)`, `acoth(1)`, `asech(2)`, `asech(0)`, `acsch(0)`, `asec(1/2)`, `log(0)`, `log(-1)`, `log(2-3)`, `ln(sqrt(2)-2)`, `log_2(-8)` (written `log(-8)/log(2)` and in any `log` base syntax the engine supports), `sqrt(-1)`, `sqrt(2-3)`, `(-4)^(1/2)`, `(-2)^(1/4)`, `0^(-2)`, `0^0`, `sqrt(-2)*sqrt(-2)`, `log(sin(0))`, `asin(2)+5`, `sin(acos(3/2))`, `(1-1)/(1-1)`.
- *Defined controls (must not change)*: `asin(1)`, `acos(-1)`, `acosh(1)`, `atanh(0)`, `acoth(2)`, `asech(1)`, `ln(1)`, `sqrt(0)`, `(-8)^(1/3)` (= -2 by the documented real-root rule), `tan(pi/4)`, `sec(0)`, `cot(pi/2)` (= 0), `csc(pi/2)`, `factorial(0)`, `gamma(1)`, `sqrt(2)^2` (= 2), `exp(log(5))`, `asin(sin(1))`, `acosh(cosh(2))`, `abs(-3)`.
- *Symbolic (constraints, not undefined)*: `acosh(x)`, `sqrt(x-5) + 1`, `log(x^2 - 1)`, `asin(x/2)`, `1/(x - 3)`, `tan(x)`.
- *COMPLEX parity*: every REAL-undefined **domain violation** above has a defined principal value in COMPLEX (check against mpmath complex evaluation), while genuine poles remain undefined.
- *Operations*: `limit(log(x), x, -1)`, `sum(sqrt(k - 5), k, 1, 10)` (terms undefined for k < 5), `integrate(1/sqrt(1 - x^2), x, 0, 2)`, `solve(sqrt(x - 5) = -1, x)`.
- *Property test*: seeded random expression trees (depth <= 3) over rational leaves, multiples of pi and the registry functions. Oracle = your own small **real-mode interpreter** (a *separate* rule table written independently, `fractions.Fraction` for exact leaves, `mpmath` at 60 digits otherwise). Compare the defined/undefined classification and, when defined, the value (to 1e-30). Any disagreement is a finding to investigate - never "fix" both sides to agree blindly.

---
## 7. Issue 12 (extra) - `solve(<inequality>)` silently answers "No solution"
**Evidence.** `solve(x^2-4>0, x)`, `solve(x^2+1>0, x)` and `solve((x^2-4)/(x+1) >= 0, x)` all return `ExactResult` "No solution" (the second should be "all real numbers"). `solve_inequality(...)` on the same inputs is correct, so the inequality solver exists but is not reached.
**Required.** Route by relation kind where the `Query` is built (text, MathJSON, CLI, `preview`, `explain`): `<, <=, >, >=` and chains `a < f(x) <= b` -> inequality solver; `!=` -> all reals except the roots; `=` -> equation solver. The equation path must **refuse** a non-equality relation (typed `unsupported_operation`, never "No solution"); an exact empty set may only come from the verified solution-set machinery. Systems of inequalities: intersect if the existing code supports it, else typed `unsupported_operation`.
**Generalization matrix.** linear (with sign flip), quadratic, cubic with a double root, rational (do not multiply by a sign-changing denominator), absolute value (`abs(x+2) < abs(x-4)`), radical (`sqrt(x+3) > x+1`), exponential/logarithmic (`log(x-1) <= 2`), `!=`, chains, all-real (`x^2 + 1 > 0`), empty (`x^2 + 2*x + 2 <= 0`). Oracle: an independent sign-chart/mpmath scan at exact endpoints and both sides of every breakpoint (as in a truth-table scan), plus a seeded random generator of polynomial/rational inequalities with rational roots.

---
## 8. Issue 8 - version string, `__version__`, honest `capabilities()`
**Evidence.** `pyproject.toml` has `version = "0.1.0"`, the package exposes no `__version__`, `CHANGELOG.md` is "Unreleased". The benchmark therefore reports `0.1.0` for a build that contains the whole V2 feature set.
**Required.**
1. Bump the version to **`0.2.0`** in `pyproject.toml`; expose `stepsolver.__version__` via `importlib.metadata.version("stepsolver")` with a safe fallback for source checkouts; a test asserts it equals the `pyproject.toml` version. Keep `SCHEMA_VERSION` (bump only for a *breaking* payload change - additive optional fields do not bump it).
2. `stepsolver.capabilities()` returns `{schema_version, engine_version, limits, features}`. `limits` come from `DEFAULT_ISOLATED_LIMITS`; `features` is a `dict[str, bool]` over exactly these ids: `arith fraction mixed_number power root percent pi_e infinity abs factorial inequality equation system log ln_exp trig trig_reciprocal trig_inverse hyperbolic hyperbolic_inverse degrees dms function_def sign list subscript sequence limit limit_one_sided derivative derivative_var derivative_nth integral integral_definite sum ode combinatorics complex conjugate matrix determinant`.
3. **Truthfulness is enforced by tests**: every feature owns a small table of *executable probes* (query, options, expected status). A true flag requires **all** its probes to pass; a false flag requires that at least one probe still fails (so stale flags are caught). Features delivered by prompts 2 and 3 (`sign`, `conjugate`, `trig_reciprocal` closed forms, ...) stay `false` now and are flipped in those prompts together with their probes.
4. `CHANGELOG.md`: open a `0.2.0` heading with a "Contract changes" subsection (additive `reason_code`/`subexpression` on `UndefinedResult`, the `ReasonCode` enum, `capabilities()`, `__version__`). If JSON schemas are published in the repo, extend them and add a drift test; do not duplicate an existing mechanism.

---
## 9. Acceptance checklist (all must hold)
- [ ] Every table above reproduced as a failing test first; all green now.
- [ ] Every generalization matrix implemented as parametrized tests **plus** the seeded property/fuzz tests described, with independent oracles.
- [ ] >= 20 held-out probes per issue written *before* implementing, results reported.
- [ ] No branch on case ids / literal benchmark values anywhere in `src/`.
- [ ] `make bench` shows no regression; the V1/V2/Hard JSONL suites stay 100%.
- [ ] Locally predicted external-benchmark effect: V3 `DM` 34/34, honesty 100, G1 PASS, zero `runtime_error` from unsupported functions, `ParseError`-only exceptions.
- [ ] Docs: `docs/domains.md` (real-domain table + defaults), `docs/capability-matrix.md`, the new ADR, `docs/isolated-runner.md`, `CHANGELOG.md`.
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
