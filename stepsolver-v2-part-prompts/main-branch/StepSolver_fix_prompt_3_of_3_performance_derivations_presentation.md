# StepSolver fix prompt 3/3 - Quality (performance, derivation quality, printers and presentation)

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


**Prerequisite:** prompts 1 and 2 are merged (typed results, shared rule registry, new functions, exact-constant normaliser, interval-wise verification). This prompt does **not** change what answers are produced; it changes how fast, how well explained and how cleanly printed they are. Every behavioural test from prompts 1-2 must stay green.

## 3. What this prompt must deliver (scoreboard)
| Metric (external benchmark, same machine/config as the last run) | Now | Required |
|---|---|---|
| V3 warm median latency / p95 (SymPy direct: 8 ms / 146 ms) | 24 ms / 659 ms | **<= 12 ms / <= 200 ms**, no single case > 1.0 s |
| Cold start: `import` to ready / first solve (SymPy ~480 ms) | 780-1016 ms / ~235 ms | import overhead over bare `import sympy` **<= 100 ms**, first solve **<= 150 ms** |
| ODE family (all 16 cases 0.6-1.1 s, median 710 ms) | 710 ms | **<= 250 ms** median |
| Sums / products (SQ09 0.9 s, CB14/CB15 1.1 s, SQ11 1.6 s; the infinite telescoping sum `sum(1/(k*(k+2)), k, 1, oo)` spends 2.3 s in 85 `simplify` calls) | ~1 s | **<= 150 ms** |
| Integrals median (IN12 3.5 s before giving up) / inequalities / limits | 190 / 166 / 103 ms | **<= 100 / 80 / 80 ms** |
| Performance component (V1 81.2, V2 79.8, Hard 57.0, V3 61.7) | 57-81 | highest component gain achievable: match or beat 2x SymPy's p95 on common cases |
| Derivation score (automated rubric, mean/10) by V3 category | TR 5.4, AN 7.6, CB 8.4, DM 8.5 | **>= 9.5 mean in every category, no case < 8** |
| Banned generic steps in V3 results (`Apply algebraic identities` 75, `Verify the exact result` 43) | 118 | **0** |
| Printer defects (`a + -b`, unsorted series, boolean-expression inequalities, `AccumBounds` leak) | present | **0** |
| All correctness gates and suites | 100% (after prompts 1-2) | unchanged |
Order of work: **9 -> 11 -> 10** (performance first so that the later, heavier derivation work is measured; printing before derivations because steps use the printers).

---
## 4. Issue 9 - performance
**Measured hot spots (profile on `main`; re-profile yourself first with `cProfile`, `python -X importtime`, and a call counter).**
- `dsolve(diff(y(x), x) = 2*x*y(x), y(x))`: ~890 ms, of which SymPy `classify_ode` ~600 ms (about 34 pattern `match` calls - it classifies against *every* ODE type) and repeated `solve` calls ~470 ms.
- `sum(1/(k*(k+2)), k, 1, oo)`: ~2.3 s in-process; `_derive_telescoping_rational_sum` alone ~1.3 s with **85 `sp.simplify` calls**.
- Finite sums with tiny bounds take ~1 s in the external benchmark (`sum(1/(k*(k+1)), k, 1, 10)` ~0.9 s, `sum(binomial(10,k), k, 0, 10)` ~1.1 s) although direct exact evaluation takes microseconds. Re-measure these yourself.
- Cold start: `import stepsolver` ~480 ms (bare `import sympy` ~250-300 ms); everything (graph/learning/scene/statistics/geometry subsystems, SymPy ODE/stats modules) is imported eagerly.
- `integrate(1/(x*sqrt(x^2-1)), x)` spends ~3.5 s and then gives up (no time budget).
**Required general mechanisms (none of them may be tuned to a particular input):**
1. **Targeted ODE classification.** Implement a cheap own classifier for the families `derivation/odes.py` already derives (separable, linear first order, Bernoulli, homogeneous degree-0, exact, constant-coefficient linear of any order with polynomial/exponential/trig forcing, Euler-Cauchy, direct integration `y^(n) = f(x)`, autonomous). Call `sp.dsolve(..., hint=<chosen hint>)` (or solve the characteristic polynomial directly) and fall back to full SymPy classification only when the own classifier returns nothing. Cache by canonical form. Never run the exhaustive classification when a hint is known.
2. **Simplification budget.** Replace blanket `sp.simplify` in derivations and in `_simplify_expression` by a *staged* normaliser chosen by expression class (`expand` / `cancel` / `together` / `apart` / `factor` / `powsimp` / `trigsimp`), memoised on a canonical key (`srepr`). Telescoping sums: one `apart`, then shift-matching on the partial-fraction terms with no `simplify`. Add a **deterministic call counter** for `simplify`, `solve`, `dsolve`, `classify_ode`, `integrate` (debug hook) so that tests can assert call-count budgets instead of flaky wall-clock times.
3. **Fast exact paths.** Finite numeric sums/products up to ~10^4 terms: exact evaluation with `int`/`Fraction` (the *derivation* still presents the closed-form formula; evaluation is separate from explanation). Power sums, geometric, arithmetic and binomial sums by direct formula before any general machinery.
4. **Lazy imports.** Import heavy subsystems and SymPy submodules on first use; keep the public names via module `__getattr__` where needed (typing and Pyright must stay clean). Measure with `python -X importtime -c "import stepsolver"` before and after and report the top-10 imports. A test asserts that `import stepsolver` does not import the heavy subsystems (list them from the importtime output).
5. **Memoisation** of parse -> convert -> backend per `(query text, options)`; `clear_caches` must clear everything; no cross-domain/option leakage; state the thread-safety guarantee.
6. **Time budgets.** Every heavy stage honours a soft budget (use the existing option if one exists, otherwise add one with a default of ~2 s) and returns `UnsolvedResult(reason_code="timeout")` instead of grinding. Cancellation must leave no corrupted cache.
7. **Regression guards.** Add `scripts/profile_hotspots.py` (prints a per-family latency table) and `tests/test_performance_budget.py`: (a) *call-count* assertions per family (deterministic), (b) generous wall-clock guards at ~3x the targets, marked so they can be excluded on slow CI. Extend `make bench` to include the V3 families if you extracted them.
**Generalization matrix (families with seeded random parameters, not benchmark ids).** ODEs: for each of the 8 classes above, 10 random instances with random small rational coefficients and shifts; sums: telescoping `1/((k+a)(k+b))` with random integers, geometric with random ratios, power sums `k^p` for `p = 1..6`, binomial sums, finite with bounds up to 10^3; integrals: hyperbolic and trig powers, partial fractions with random rational roots, inverse-trig forms; inequalities: random rational/abs inequalities with rational roots; limits: L'Hopital families. For each: correctness (independent oracle) **and** latency/call-count within budget. Report a before/after table per family (median and p95).

---
## 5. Issue 11 - printers and presentation
**Evidence (verified on `main`).**
| Defect | Example output today | Required |
|---|---|---|
| Double signs | `log(abs(x + 1)) / 2 + -log(abs(x - 1)) / 2`, `atan(x) / 2 + -x / 2 + x ^ 2 * atan(x) / 2` (IN03, IN04, IN10, IN18, IN20) | `log(abs(x + 1))/2 - log(abs(x - 1))/2` |
| Series order / SymPy internals | `series(log(x), x, 1, 5)` -> `-1 - (x - 1)^2/2 + (x - 1)^3/3 - (x - 1)^4/4 + x + O((x - 1)^5, [x, 1])` | `(x - 1) - (x - 1)^2/2 + (x - 1)^3/3 - (x - 1)^4/4 + O((x - 1)^5)` |
| Inequality results are raw boolean expressions | `solve_inequality((x^2-4)/(x+1) >= 0, x)` -> `(2 <= x) | ((-2 <= x) & (x < -1))`, LaTeX `\mathtt{...}` | typed interval set printed `[-2, -1) U [2, oo)` / `[-2,-1) \cup [2,\infty)` |
| SymPy object leak | `integrate(sin(x), x, 0, oo)` -> answer text `AccumBounds(0, 2)` | `DivergentResult` (no limit: the partial integrals oscillate between 0 and 2) |
**Required general mechanisms.**
1. **Sign folding at term level** in the ASCII *and* LaTeX printers (find where sums are joined: `formatter.py`, `latex.py` or equivalents): a term with a negative numeric coefficient, `Mul(-1, ...)`, a negative fraction, or a leading unary minus is printed as ` - |term|`; no `+ -`, `- -`, `-(-x)`; leading negative term stays `-a + b`; parenthesise only where precedence requires; `-(a + b)` stays correct. LaTeX: `\frac{-a}{b}` -> `-\frac{a}{b}`.
2. **Canonical term order**, documented in `docs/` and identical across ASCII/LaTeX/JSON: one-variable polynomials by descending degree (ascending for series), constants last (descending) / first (ascending), multivariable by total degree then lexicographic; stable and idempotent.
3. **Series values**: produce and print expansions in powers of `(x - x0)` in ascending order with `O((x - x0)^n)` (`O(x^n)` for `x0 = 0`); substitute `x = x0 + t`, expand in `t`, then print back in `(x - x0)`. No SymPy internals (`[x, 1]` argument lists, `x + (-1)` mixtures).
4. **Typed solution sets for inequalities.** Return the interval-set value described in `docs/solution-sets.md` and `docs/interval-notation.md` (sorted, disjoint, merged; `\emptyset`, `\mathbb{R}`, isolated points `{3}`, unions) instead of a relational `ScalarValue`; keep the relational form available as an option or note. Applies to `solve_inequality`, to `solve` on inequalities (issue 12) and to every path that currently returns a boolean expression. Payload change is additive (new result kind/fields documented; check `SCHEMA_VERSION` rules).
5. **SymPy-leak firewall.** One final sanitiser between the backend and the value layer: `AccumBounds` -> `DivergentResult(NONFINITE)` with the bounds in the message; unevaluated `Integral/Sum/Product/Limit` -> `UnsolvedResult`; raw `Piecewise` -> a typed piecewise value or conditions in notes; `RootOf`, `Dummy`, `ImageSet`, `ConditionSet`, `Order` that cannot be mapped -> typed `UnsolvedResult(reason_code="backend_error")`. Nothing SymPy-specific may reach `formatted_ascii`, `result_latex` or JSON.
6. **LaTeX hygiene**: `\mathtt{...}` fallback only for genuinely unprintable values; `abs(x)` -> `|x|`; natural log as `\ln`; consistent function names (`\sin`, `\operatorname{sech}`, `\operatorname{sgn}`), matrices, sets, derivative notation.
**Tests (all families, seeded):**
- *Golden formatting tests* for each defect class (sign folding with integer, fractional, symbolic, nested coefficients; series at `x0 = 0, 1, -2`; interval sets: empty, all reals, point, unions, unbounded ends, open/closed mixes).
- *Round-trip / meaning-preservation property*: random expression trees (seeded) -> format -> **parse back** -> numerically equal to the original at random points (independent mpmath oracle) and structurally canonical; the printer must be idempotent.
- *Banned-pattern scan*: regexes `\+ -`, `- -`, `\* 1\b`, `\b1 \*`, `\^ 1\b`, `\(\(`, `AccumBounds`, `\bzoo\b`, `\bnan\b`, `Integral\(`, `Sum\(`, `Limit\(`, `Piecewise\(`, `\\mathtt` over `formatted_ascii`/`result_latex` of **every** result produced for the V1/V2/Hard JSONL suites plus all V3 cases you extracted (Appendix A).
- *Interval-set invariants* on random unions (sorted, disjoint, merged, round-trip through the relational form).

---
## 6. Issue 10 - derivation quality
**Evidence.** Automated derivation score (mean /10, V3): TR 5.4, AN 7.6, CB 8.4, DM 8.5 against >= 9.5 elsewhere. In the V3 results the generic fallbacks appear 118 times: `Apply algebraic identities` (`derivation/algebra.py`, two sites) 75 times - 22 TR answers consist of that single step - and `Verify the exact result: The symbolic backend computed this exact value and the result was checked before display` (`sympy_backend.py`, `_generic_exact_step`) 43 times, even for `sum(k^2, k, 1, n)` and `permutations(10,3)`. `AGENTS.md` forbids exactly this opaque style. Also: for `1/0`, `0/0`, `0^(-1)` step 1 prints only the *denominator* as before/after ("Simplify the denominator: 0 -> 0"), which is not a transformation of the problem expression and cannot be chained or audited.
**Required.**
1. **Make the generic fallbacks unreachable for supported operations.** Add a test over a large corpus (V1/V2/Hard JSONL suites, all extracted V3 inputs with their domain, and the family generators below) asserting the **step-quality invariants** (not answers): no rule/explanation from the banned set (`Verify the exact result`, `Apply algebraic identities`, `Compute exact result`, the "symbolic backend computed" wording); >= 2 steps unless the input is atomic (a literal, or a single elementary operation); every step has a non-empty explanation and LaTeX; the last step states the result.
2. **Step audit utility** (`stepsolver.step_audit`, used by tests and offered in the CLI as a debug flag): (i) the first `before` is equivalent to the query expression, (ii) `after_i` is equivalent to `before_(i+1)`, (iii) `before_i` and `after_i` are numerically equal for equivalence-type steps (mpmath, random points, certified domain), (iv) the last `after` matches the final result. The external benchmark's checker does the same, so a failure here predicts a failure there.
3. **Whole-expression steps.** `before`/`after` always carry the *whole* expression at that moment. To highlight the sub-expression being analysed add an **additive optional** `focus` field (and optionally `kind: "analysis"` for steps that explain a condition without changing the expression); update presentation, JSON schema docs and the changelog. Undefined results become: (1) identify the offending sub-expression (`focus`), (2) show why (the denominator is 0 / the argument violates the rule), (3) conclude undefined - with whole-expression `before/after`.
4. **New derivation families** (parametric templates, not per-input scripts):
   - *Exact trigonometric values:* reduce the angle modulo `2*pi`, find the quadrant and reference angle, determine the sign, read the special-angle value; reciprocal functions as `1/value` followed by rationalisation; angles such as `pi/12`, `pi/8` via sum/difference or half-angle formulas; when a value is a genuine known constant (e.g. `cos(pi/5)`) say *why* (regular pentagon) instead of a generic step.
   - *Inverse trigonometric:* principal-range reasoning and right-triangle construction for compositions (`sin(acos(3/5))`), then the sum/double-angle formula for multiples.
   - *Hyperbolic and inverse hyperbolic:* definition via exponentials/logarithms, substitution `exp(log a) = a`, algebraic simplification (built in prompt 2; make the wording and structure uniform).
   - *Degree, DMS and radian:* multiply by `pi/180`; for DMS convert `d + m/60 + s/3600` first (including the carry cases `44 deg 59' 60'' = 45 deg`).
   - *Combinatorics:* expand the factorials, cancel the common factorial, multiply what remains (`10*9*8`); the symmetry shortcut for `nCr`; Pascal's rule; the binomial theorem for sums.
   - *Sums and products:* name the formula (arithmetic series, power sums via Faulhaber, geometric, telescoping with the partial-fraction decomposition shown, binomial theorem) and *apply it*; delete the use of `_generic_exact_step` for `SUM`/`PRODUCT`.
   - *Truth checks* (`simplify(a = b)`, inequalities between constants): evaluate both sides exactly, compare, state true/false.
   - *Sign / complex / domain / pole explanations* (prompts 1-2): keep them in the same structured style.
5. **Rubric alignment without gaming.** The external automated rubric rewards: >= 2 steps, an explanation of reasonable length per step, natural use of the operation's vocabulary (examples - trig: special angle, unit circle, reference angle, exact value, identity, reciprocal, inverse, hyperbolic, degree, radian, convert; combinatorics: factorial, permutation, combination, binomial, symmetry, cancel; sums: series, converge, diverge, p-series, geometric, telescoping, closed form, partial fraction; complex: conjugate, modulus, i^2, polar, principal), valid transitions, and no opaque steps. Write explanations a student would actually learn from; never keyword-stuff.
**Generalization matrix (seeded families, plus the corpus in point 1).** exact trig: all six functions at every multiple of `pi/12`, `pi/8`, `pi/10` and their degree forms; inverse-trig compositions; hyperbolic and inverse hyperbolic of rational and `k*log(p/q)` arguments; DMS angles with and without carry; `nPr`/`nCr`/factorial ratios for random `n <= 40`; sums: random arithmetic/geometric/power/telescoping/binomial; complex: random Gaussian rationals (conjugate, modulus, powers, quotients); undefined and domain cases (every item of prompt 1's matrices). For each family report: mean steps, banned-step hits (must be 0), audit failures (must be 0).

---
## 7. Release readiness (end of prompt 3)
1. Convert the `0.2.0` changelog heading into the release entry (date, "Contract changes" subsection complete: additive `reason_code`, `subexpression`, `focus`, typed interval sets, `capabilities()`, `__version__`).
2. `docs/capability-matrix.md` reflects reality; every capability flag is backed by passing probes (stale-flag test green).
3. Re-extract the V3 cases (Appendix A), run **all** of them through the engine with each case's domain, and print: strictly-correct is not checkable without the judge, but you must report zero exceptions, zero banned steps, zero audit failures, zero printer-pattern hits, and the latency table. The project owner will run the four external benchmark notebooks and compare against the baselines.
4. Do not tag or publish; stop after the report.

## 8. Acceptance checklist (all must hold)
- [ ] Profile before/after tables per family; targets in section 3 met (state honestly any miss with the profile that explains it).
- [ ] Call-count and wall-clock budget tests green; lazy-import test green; `import stepsolver` overhead over bare SymPy <= 100 ms.
- [ ] Zero banned generic steps over the whole corpus; zero step-audit failures; derivation families implemented as templates.
- [ ] Printer defects fixed for ASCII and LaTeX; round-trip/idempotence/banned-pattern/interval-set tests green.
- [ ] `AccumBounds`, `zoo`, `nan`, `Integral(`, `Sum(`, raw `Piecewise` can no longer reach a printed answer.
- [ ] >= 20 held-out probes per issue written before implementing, results reported.
- [ ] No behaviour changes to answers (all prior tests and `make bench` unchanged); V1/V2/Hard stay 100%.
- [ ] Docs, schema notes and `CHANGELOG.md` updated; full quality gate green.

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
