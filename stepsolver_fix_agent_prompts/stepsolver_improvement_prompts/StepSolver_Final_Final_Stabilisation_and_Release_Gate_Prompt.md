# FINAL FINAL PROMPT — StepSolver Stabilisation, Public API Closure & Release Gate

> **This is the final implementation pass. Do the work in the current repository; do not produce another planning document instead of implementing.** The goal is to close the remaining verified defects, preserve the substantial gains already achieved, rerun all benchmark suites, and leave the project with a clear, evidence-backed release decision.

## Mission

You are working on the existing StepSolver codebase. Complete a narrowly scoped final stabilisation pass covering:

1. Correct real-versus-complex domain propagation for equation solving.
2. Complete public serialization of `UniversalSolutionValue`, `NumericResult`, and `SingularMatrixResult`.
3. Reliable native `nsolve` result delivery.
4. Native ODE parsing, dispatch, and benchmark construction without per-case adapter overrides.
5. Correct real logarithmic antiderivatives and a mathematically valid verification path for R06.
6. A clean structured negative result for singular-matrix inversion.
7. Full regression and hard-gate verification across the Core 72, V2 Stress 141, and Hard & Adversarial 89 suites.

This is **not** a rewrite, a new solver architecture, or a new escalation/router project. StepSolver remains the intended primary calculation engine. Do not replace it with SymPy Direct, SmartSolver, or another package. Use the existing symbolic backend behind StepSolver's API where appropriate, but keep StepSolver's safe parser, typed results, derivation system, domain semantics, and public API as the authoritative interface.

**Do not ask for more information or stop after proposing a plan.** Inspect the repository, make the changes, test them, and report honestly. If an external blocker makes one item impossible, complete everything else and provide precise reproduction evidence for that blocker.

---

## 0. Ground truth from the latest supplied runs

Use the following as the current failure map. Confirm it against the actual checked-out code and reproduce it; do not assume the root cause without inspection.

### V2 Stress Suite — 141 cases

Latest supplied run:

- StepSolver version: `0.1.0`
- StepSolver commit: `d965b46ee2fc9a3c0e742cdcdd4b1a4de89c9b3d`
- Strictly correct: **130/141**
- Covered: **131/141**
- Status counts: 130 valid, 4 invalid answers, 5 runtime errors, 2 unsupported.
- Overall score: **92.13/100**.
- Derivations available: 139/141; mean final derivation score: **9.15/10**.
- G2 invalid/fabricated derivations: PASS.
- G3 untrusted-input safety: PASS; canary rejected with `ParseError`.
- G4 licence: PASS (MIT).
- G1 critical correctness: FAIL, due to C15.

The 11 strict failures are:

| Case(s) | Latest observed status | Evidence / meaning |
|---|---|---|
| C10, C14, L08 | `invalid_answer` | Internal `UniversalSolutionValue` is serialized by the benchmark worker as `{"kind":"unknown", ...}`. The human-readable result and derivation correctly say all admissible real values; L08 also carries exclusion `x != 1`. This is a typed serialization/canonicalization defect. |
| C15 | `invalid_answer` | `solve(x^2 + 4 = 0, x)` returns `{-2*i, 2*i}` although the case domain is real and the expected real solution set is empty. The raw reply records `domain_assumption_passed: false`. |
| K03, K08, K09, K10, K11 | `runtime_error` | The engine computes numerical roots, useful derivation steps, and very small residuals, but the worker exits with `UnexpectedResultType: NumericResult`. This is a result-contract/serialization failure, not evidence that the root-finding calculations failed. |
| J05, J06 | `unsupported` | The V2 worker's `_build()` has no native `dsolve` mapping for these case records, so it reports `no_api`. |

The numerical values already present in the latest raw replies are:

| Case | Equation | Guess | Computed value in raw reply | Reported residual |
|---|---|---:|---:|---:|
| K03 | `cos(x) = x` | 0.7 | 0.739085133215161 | 2.74e-16 |
| K08 | `x^3 - 2*x - 5 = 0` | 2 | 2.09455148154233 | 1.53e-19 |
| K09 | `exp(-x) = x` | 0.5 | 0.567143290409781 | 4.46e-15 |
| K10 | `sin(x) = 1/2` | 0.5 | 0.523598775598299 | 1.18e-17 |
| K11 | `ln(x) = 1` | 2.5 | 2.71828182845905 | 1.14e-22 |

The latest 141-case file also contains the Core 72 subset. Filtering its `suite == "core_72"` rows gives **70/72** strict correct; the two failures are C10 and K03. The remaining 69 are the V2 stress additions.

### Hard & Adversarial Suite — 89 cases

Latest supplied run:

- StepSolver version: `0.1.0`
- StepSolver commit: `d965b46ee2fc9a3c0e742cdcdd4b1a4de89c9b3d`
- Strictly correct: **88/89**
- Coverage: **89/89**
- Overall score: **96.09/100**.
- Derivation mean: **9.23/10**.
- G2: PASS; G3: PASS; G4: PASS.
- G1: FAIL because R06 is reported `wrong_value`.

Important case details:

| Case(s) | Latest observed status | Evidence / meaning |
|---|---|---|
| R06 | `invalid_answer`, `wrong_value` | Worker returns `-log(abs(x + 1))/2 + log(abs(x - 1))/2 + C`, with restrictions `x != -1` and `x != 1`. This is mathematically equivalent to `1/2*log(abs((x - 1)/(x + 1))) + C`; its derivative is `1/(x^2 - 1)` on every real interval in the domain. The supplied judge currently differentiates using a non-real-assumed symbol and calls the equivalence checker with `domain="complex"`; this can leave `re(x)`, `im(x)`, and `Derivative(re(x), x)` terms when differentiating `log(Abs(...))`. Independently verify this before changing solver mathematics. |
| T06 | counted `valid`, but flagged for manual review | Worker emits good explanatory steps for determinant 0 and rank 1 < 2, but its result conversion ends in `UnexpectedResultType: SingularMatrixResult`. The judge accepts the error text as a negative result. This is not a clean public result contract; serialize the typed singular outcome rather than leaking `UnexpectedResultType`. |
| U01–U07 | currently strictly correct | All seven ODEs produce valid solution families and substitution checks, but all seven are marked `adapter_overrides=True` because the worker uses case-specific `adapter_inputs`. Replace these overrides with generic construction from `problem.ode`, `problem.func`, and `problem.var`. |

The Hard Suite's five trigonometric cases P01–P05 currently pass **5/5**. The V2 category E (which includes trigonometric evaluations/identities) passes **13/13**. Preserve this functionality. K10 is also a numerical trigonometric equation; its root is already computed correctly but its `NumericResult` is rejected after computation.

### Do not conflate the issues

- C10/C14/L08: computation succeeds; result type serialization is wrong.
- C15: domain information is not reaching the solve semantics; this is a genuine correctness defect and the G1 blocker in V2.
- K03/K08/K09/K10/K11: numerical computation succeeds; the worker cannot serialize the returned result type.
- J05/J06: missing native worker mapping/parser support.
- U01–U07: mathematics currently passes, but the adapter relies on per-case override strings.
- R06: verify whether the solver result is mathematically wrong or the real-domain judge is using incorrect assumptions. Do not rewrite a correct antiderivative to satisfy a faulty symbolic simplification.
- T06: the negative mathematical conclusion is correct, but the typed public result is not serialized cleanly.

---

## 1. Non-negotiable implementation rules

1. **Inspect before changing.** Record current branch, commit SHA, dirty working-tree status, package version, Python/SymPy versions, public API, parser, operation enum, result class hierarchy, result serializers, worker adapters, and test/benchmark commands.
2. Do not overwrite or discard pre-existing user changes. Do not reset, clean, or force-checkout the repository. Use a dedicated branch/worktree only if it is safe and compatible with the existing workflow.
3. Reproduce each applicable failure from the current checkout and preserve its raw request, raw reply, typed result, steps, traceback/error, and judge verdict.
4. Fix reusable abstractions, not case IDs. Never put `if case_id == "C15"` or similar benchmark-specific logic in StepSolver core. Case IDs may appear in test names and test reports only.
5. Keep mathematical computation, internal result values, serialization, worker adaptation, and benchmark judging as separate layers. A correct internal result that becomes `unknown` or `UnexpectedResultType` is not a mathematical solver failure.
6. Do not weaken tests, hard gates, reference answers, tolerances, domain requirements, coverage requirements, or scoring weights. Do not skip cases or downgrade failures to warnings to get a green report.
7. Do not fabricate derivation steps, Newton iterations, residuals, solution constants, or verification claims. Every displayed step must reflect the computation actually performed.
8. Preserve the safe parser and allow-list. Never introduce `eval`, `exec`, arbitrary Python parsing/evaluation, unsafe attribute access, or a new string-to-code shortcut.
9. Do not add a new symbolic solver, external model, routing layer, cloud dependency, or runtime dependency unless a concrete technical need is demonstrated. Prefer existing StepSolver/SymPy/mpmath dependencies.
10. Add tests at the appropriate levels: unit tests, public API tests, serializer round-trip tests, worker-protocol tests, benchmark adapter tests, and regression tests.
11. Run focused tests after each workstream, then the entire project test suite, then all available benchmark suites.
12. Preserve working trig functionality, the strong derivation framework, parser security, exact arithmetic, and prior gains in simplification, integration, inequalities, matrices, limits, series, and other passing categories.
13. If an issue already works in the current checkout, provide a focused test and one-case benchmark reproduction proving it; do not rewrite working code.
14. Do not claim the final release gate passes until raw benchmark rows confirm it. A score alone is not proof.

---

## 2. P0 — Correct real/complex domain propagation (C15, plus general solve tests)

### Observed defect

The V2 case has `domain: "real"`, but the raw StepSolver reply says `domain_assumption_passed: false` and returns complex roots for:

\[
x^2+4=0.
\]

The correct real solution set is empty. The complex solution set is \(\{-2i,2i\}\), which must remain available when complex solving is explicitly requested.

### Required work

1. Trace domain data end-to-end: case metadata -> worker builder -> query/API -> parser/AST -> solve operation -> backend set/domain argument -> typed result -> serializer. Find where the domain is lost.
2. Define one documented domain contract for the public solve API. Avoid contradictory defaults between the public library, CLI/string parser, calculator adapter, and benchmark worker.
3. Ensure a real-domain request reaches the symbolic solve operation as a real set/domain argument. Do not solve over the complex domain and merely filter displayed roots afterward if the backend can solve directly over the intended domain.
4. Preserve complex solving as a supported, explicit capability. Do not globally delete complex roots or silently force every solve to real.
5. If the string operation needs an explicit domain argument/keyword, add it safely to the parser and document it. Keep old valid calls backward compatible where possible.
6. The benchmark worker must pass the case's declared domain instead of hardcoding `domain_assumption_passed: false`. That diagnostic flag may be true only when the domain was genuinely passed to and honored by the solver.
7. Return a typed empty/no-solution set for a real equation with no real roots. Preserve explanatory steps, including the discriminant/domain conclusion.
8. Ensure domain metadata is retained through the public result and canonical worker representation.

### Acceptance tests

- Real domain: `solve(x^2 + 4 = 0, x)` under the benchmark's real-domain contract -> empty real set.
- Complex domain: the explicitly complex variant -> both `-2*i` and `2*i`.
- Real quadratic with two real roots -> both real roots.
- Real quadratic with a repeated real root -> one mathematically correct distinct solution (unless multiplicity is explicitly modeled).
- Parametric equations retain parameter semantics and domain.
- The V2 C15 raw row records that the domain was actually propagated and returns the empty set.
- V2 hard gate G1 no longer lists C15.

---

## 3. P0 — Complete typed result serialization (Universal, Numeric, Singular Matrix)

### General requirement

Inspect every concrete public result type and make the serializer exhaustive. Known, supported typed result classes must never fall through to `{"kind":"unknown"}` or `UnexpectedResultType`. Preserve the typed result internally; do not flatten it prematurely into an ambiguous string.

Add explicit type coverage to the central public serializer and the benchmark worker conversion. If the project has multiple serialization boundaries, document and test each one. Add a test that fails when a new result subclass is added without a serializer mapping (for example, an exhaustive registry/enum check or explicit visitor).

### 3A. `UniversalSolutionValue` — C10, C14, L08

Current raw replies show the internal value is already correct:

- C10: `UniversalSolutionValue(domain=REAL, exclusions=())`.
- C14: same.
- L08: `UniversalSolutionValue(domain=REAL, exclusions=(1,))`.

Required implementation:

1. Serialize the type as a documented universal solution set, not an unknown object representation. The benchmark canonical form may be equivalent to:

```json
{
  "kind": "all",
  "domain": "Reals",
  "exclusions": []
}
```

2. Preserve exclusions in a structured field. For L08, retain `x != 1`; do not report every real number without the exclusion.
3. Keep domain and exclusions separate: the set is all reals subject to the excluded points.
4. Update deserialization/canonicalization and benchmark `_canon` as necessary so C10/C14/L08 are judged as universal solution sets.
5. Keep the explanatory identity derivation; do not replace it with an opaque final statement.
6. Handle other supported domains and multiple exclusions generically.

Acceptance:

- C10 -> all real x.
- C14 -> all real x.
- L08 -> all real x except 1.
- Add identities with at least one other excluded denominator root and an identity with no exclusions.
- No known universal result becomes `kind: unknown` at any boundary.

### 3B. `NumericResult` — K03, K08, K09, K10, K11

The current engine already computes the roots and derivation steps; the worker's fallback currently turns the typed result into `UnexpectedResultType: NumericResult`.

Required implementation:

1. Inspect the actual `NumericResult` fields and public semantics; do not guess attribute names from the raw text.
2. Give it a stable, documented public/JSON contract containing at least:
   - `kind: "numeric"`;
   - target variable;
   - numerical value/root;
   - precision actually produced/requested;
   - convergence status;
   - residual or independently reproducible verification data where available;
   - method/initial guess metadata when the implementation genuinely has it.
3. Update worker `_val` / `_canon` (or current equivalents) to serialize this type without throwing. Adapt it to the benchmark's expected numeric-root representation while preserving the public typed object.
4. Keep `nsolve` a distinct operation. Do not remap it to symbolic `solve` or discard its initial guess.
5. Preserve the initial guess and target variable from input all the way through dispatch.
6. Validate the numerical result using the residual and requested tolerance. Reject or return a typed non-converged outcome if convergence is not achieved.
7. Derivation steps must reflect the algorithm actually used. Do not claim Newton-Raphson or emit fabricated iteration values unless those iterates were computed and retained by the numerical routine. If the routine uses a bounded Newton method, record it accurately; if it delegates to SymPy `nsolve`, describe the method without inventing undocumented iteration details.
8. Handle bad guesses, non-convergence, malformed argument counts, multiple roots/branches, and invalid domains with typed outcomes and useful messages.
9. Ensure output precision is not overstated. If the result is only a double-precision float, do not claim 30 exact decimal digits.

Acceptance:

- K03, K08, K09, K10, K11 complete through the public API and worker, with no `UnexpectedResultType`.
- Each numerical root matches the independently validated benchmark reference within the existing case tolerance.
- Each residual is actually computed and within the declared tolerance.
- Initial guess, variable, and value survive JSON round-trip.
- Add tests for a non-converging guess, an invalid guess, and malformed `nsolve` calls.
- Existing symbolic `solve` behavior remains intact.

### 3C. `SingularMatrixResult` — T06

T06 currently contains two useful steps: determinant is 0; rank is 1 < 2; therefore no inverse exists. The worker then emits `UnexpectedResultType: SingularMatrixResult`. The judge happens to accept the text as an expected negative result, but flags it for manual review.

Required implementation:

1. Add a proper serializer for `SingularMatrixResult`.
2. The structured result should expose at least:
   - `kind: "singular_matrix"` (or the repository's clearly documented equivalent);
   - reason that inverse does not exist;
   - determinant (0 for T06);
   - rank and matrix dimension if computed;
   - preserved explanatory steps.
3. Do not return an empty solution set, a fake inverse, or an untyped exception.
4. If the benchmark harness has an `expect_error` comparison, make it explicitly accept this structured singular-matrix negative-result kind. The harness should distinguish a valid mathematical non-invertibility result from an accidental runtime exception.
5. Keep actual unexpected exceptions as errors; do not convert arbitrary failures into singular outcomes.

Acceptance:

- T06 returns a typed singular-matrix result from the public API and worker.
- The report clearly states determinant 0 and no inverse exists.
- The benchmark accepts the structured negative result without `UnexpectedResultType` and without a fabricated inverse.
- Add a nonsingular control test to prove ordinary inverse results still serialize correctly.

---

## 4. P0 — Complete native `nsolve` public API and worker path

This workstream overlaps the `NumericResult` serializer but must also verify the operation itself.

1. Confirm the parser allow-list exposes `nsolve` and validates the documented forms, preferably `nsolve(lhs = rhs, x[, guess])` or the API's equivalent.
2. Parse the equality and convert it to a residual equation without losing the target variable, assumptions, or initial guess.
3. Preserve `ln`/`log`, trigonometric, exponential, and polynomial input semantics consistently with existing StepSolver tokens.
4. Ensure the numerical method actually runs and returns a typed `NumericResult`.
5. Verify roots independently by substitution/residual and tolerance.
6. Ensure K10's trigonometric equation returns the numerical root near the given initial guess, while exact trigonometric evaluation and simplification remain unchanged.
7. Do not claim that `nsolve` enumerates all roots. It returns a root/local branch determined by the starting guess and method; document that behavior.
8. Add tests where different starting guesses converge to different valid roots (for example, a periodic equation) if supported, and tests for non-convergence.

The exact trigonometric functionality already passing must be protected:

- Hard Suite P01–P05: 5/5.
- V2 category E: 13/13.
- K10: numerical equation `sin(x) = 1/2` near 0.5, expected root near `0.5235987756`.

Do not rewrite the trigonometric subsystem to fix numeric-result serialization.

---

## 5. P1 — Native ODE parsing and adapter construction (J05, J06, U01–U07)

### Current evidence

- V2 J05/J06 are unsupported because the benchmark worker `_build()` has no `dsolve` mapping.
- Hard Suite U01–U07 are mathematically correct, with valid ODE families and substitution checks, but every one is marked as a case-specific adapter override.
- The case data contains the ODE in `problem.ode`, plus `problem.func`, `problem.var`, and sometimes `problem.order`.
- The ODE representations include `Derivative(y(x), x)` and `Derivative(y(x), (x, 2))`. The override strings currently rewrite these to `diff(...)`.

### Required implementation

1. Inspect current parser AST and ODE operation; do not assume the previous `dsolve` work is complete merely because U01–U07 pass.
2. Add a generic `dsolve` mapping in the benchmark worker based on structured case data. It must construct the native query from `problem.ode`, `problem.func`, and `problem.var` without reading the case ID and without preferring `adapter_inputs.stepsolver` for ODE cases.
3. For residual-form ODE input, construct the equation as `ode_expression = 0`. If the case format already provides an explicit equality, preserve it. Do this with a clear generic rule, not text hacks for the seven examples.
4. Support parser/AST representations for:
   - `diff(y(x), x)`;
   - `diff(y(x), x, 2)`;
   - `Derivative(y(x), x)`;
   - `Derivative(y(x), (x, 2))`.
5. Add only the necessary `Derivative`/function syntax to the safe mathematical grammar. Never enable Python evaluation or arbitrary constructor invocation to parse these terms.
6. Preserve dependent function, independent variable, derivative order, equation sides, and any initial/boundary conditions.
7. Ensure ODE solution families and arbitrary constants are serialized as the existing typed equation/family results.
8. Keep the existing derivation and verify solution families by substitution/differentiation where feasible. Do not present backend classification as a fully expanded derivation when the method steps were not actually produced.
9. Reorder or refine adapter construction so a generic native operation takes precedence over per-case override data for operations that are now supported. Keep any legitimately needed normalisation for unrelated operations documented.

### Acceptance

- V2 J05 and J06 are supported and strictly correct.
- Hard U01–U07 remain strictly correct.
- All seven Hard ODE cases use `adapter_overrides=False` / no per-case `adapter_inputs`.
- Add first- and second-order ODE tests not copied from benchmark examples.
- Test malformed derivative syntax and an unsupported ODE form for safe typed failure.
- Overall adapter overrides remain at or below the benchmark's 2% threshold; ODE-specific overrides are 0%.

---

## 6. P0/P1 — R06 real logarithmic antiderivative and judge verification

### Correct mathematical target

For real x:

\[
\int \frac{1}{x^2-1}\,dx
=\frac12\ln\left|\frac{x-1}{x+1}\right|+C,
\qquad x\ne -1,\;x\ne1.
\]

The latest StepSolver raw answer is:

\[
-\frac12\log|x+1|+\frac12\log|x-1|+C.
\]

These expressions are mathematically equivalent on the real domain. Differentiating the StepSolver expression gives:

\[
\frac{1}{2(x-1)}-\frac{1}{2(x+1)}=\frac{1}{x^2-1}.
\]

The current Hard Suite judge's antiderivative branch appears to create a false negative for this valid real expression because it parses with `X = Symbol("x")` (not real-assumed) and passes `domain="complex"` to the derivative equivalence check. In SymPy, differentiating `log(Abs(...))` with a generic complex symbol can introduce `re(x)`, `im(x)`, and unevaluated derivatives of `re(x)`/`im(x)`. This is not a sound way to judge a real-domain antiderivative.

### Required implementation and verification

1. Reproduce R06 from the current checkout and independently verify the actual returned expression. Do not rely only on the one-line judge verdict.
2. Keep real logarithmic factors as `log(Abs(u))` where required. Do not strip absolute values to make symbolic simplification easier.
3. Capture the original denominator's real poles before partial-fraction decomposition/cancellation. For R06, both `x != -1` and `x != 1` must remain in the result/steps.
4. Verify derivative equivalence on the real domain, excluding poles, using real-assumed symbols or a mathematically sound real-interval verifier. Do not use complex-variable differentiation for a case whose declared domain is real.
5. If the benchmark judge source is in the workspace and is maintained by this project, fix the antiderivative verification in the judge in an isolated, general way:
   - parse the candidate and reference using `sp.Symbol("x", real=True)` when `case["domain"] == "real"`;
   - differentiate with respect to that real symbol;
   - compare derivative and integrand with the existing exact/numeric policy at valid points in every connected interval of the original real domain;
   - avoid poles and invalid log arguments;
   - retain the existing strict requirement that the candidate be real-valued on the required real intervals;
   - do not relax tolerance, skip the real-valuedness check, or broadly mark antiderivatives valid.
6. Add an independent unit test that confirms this candidate derivative equals the integrand at multiple valid rational sample points in all three intervals `(-infinity, -1)`, `(-1, 1)`, `(1, infinity)`.
7. If the benchmark judge is external/immutable, do not alter a copied or unrelated judge and do not corrupt solver output to appease it. Add a self-contained mathematical verification test and clearly report the external judge false-negative with reproducible evidence. The release report must distinguish solver correctness from the external evaluator defect.
8. Ensure G04 and G08 remain correct; add at least two additional rational integrals with distinct linear factors and negative/positive intervals.

### Acceptance

- StepSolver preserves the real absolute-value logarithms and both domain exclusions.
- The derivative is independently verified on every connected interval in the real domain.
- The Hard Suite judges R06 correctly if its judge is maintained in this workspace; otherwise the report documents the proven evaluator defect and does not mislabel the solver as mathematically incorrect.
- No global weakening of derivative verification or reference tolerance.

---

## 7. Public worker and adapter contract — exhaustive, not example-specific

Inspect both benchmark worker files where present (Core/V2 and Hard Suite), plus the current public API adapter used by the calculator.

1. Make supported operations construct queries from structured problem data, not one-off strings keyed by case IDs.
2. Keep operation construction for `solve`, `nsolve`, and `dsolve` distinct.
3. Ensure the worker handles every documented public result type it can receive. The current known set includes `ExactResult`, `UndefinedResult`, `DivergentResult`, `UnsolvedResult`, `UniversalSolutionValue` (inside exact results), `NumericResult`, and `SingularMatrixResult`; inspect the source for any additional concrete result types and map those too.
4. Do not silently convert unknown types to `kind: unknown` for known first-class result variants. Unknown truly-new types should produce a clear protocol diagnostic and a test failure in development, not a misleading mathematical answer.
5. `domain_assumption_passed` and `input_overrides_used` must be evidence-based, not fixed default booleans.
6. Preserve steps and restrictions when converting each result type.
7. Keep the worker JSON deterministic and stable. Add schema/round-trip tests for all result types.
8. Ensure `api_call`, `input_sent`, `native_status`, `native_flags`, `answer`, `steps`, `restrictions_reported`, and error metadata accurately describe the operation that actually ran.
9. A successful typed negative result (empty set, undefined expression, divergent limit, singular matrix) must be distinguishable from an unexpected runtime error or unsupported operation.

---

## 8. Regression protection and non-regression gates

The following already-working functionality must remain working. Add focused tests if not already present:

- Exact trigonometric evaluation and simplification: Hard P01–P05 = 5/5; V2 category E = 13/13.
- Numerical trigonometric equation solving via K10, once `NumericResult` is serialized.
- Rational simplification, cancellation, radical denesting, and domain exclusions (including M04/M08 and earlier B/L domain cases).
- Integration families already fixed in V2, including G04, G08, R07, R09, R13, R14, and R15.
- Inequality handling, systems, matrices, limits, series, summations, and ODEs currently passing.
- Derivation availability and step validity: do not regress the current zero opaque-only derivation count or zero automatically detected invalid/misrendered-step count.
- Safe-input canary rejection: malicious/unsafe Python expressions remain rejected before evaluation. Never turn G3 from PASS into FAIL/CONDITIONAL.
- Deterministic repeatability: equivalent runs must remain stable.
- No new third-party dependency without a documented, compelling reason.

Performance is secondary to correctness in this pass. Still record the same metrics under the same environment and avoid a material regression (>10% on common-case warm median or p95 on the same hardware/configuration) unless a correctness fix demonstrably requires it. Do not compare timing against a different CPU/runtime and call it a performance regression/improvement.

---

## 9. Test plan and exact release acceptance

### 9A. Focused tests

Add and run focused tests for:

- real/complex solve domain propagation;
- universal-solution result serialization with and without exclusions;
- `NumericResult` serialization and round-trip;
- all five numerical roots K03/K08/K09/K10/K11;
- numerical non-convergence and malformed `nsolve` inputs;
- native ODE syntax for both `Derivative` and `diff` forms;
- V2 J05/J06;
- Hard U01–U07 with no adapter overrides;
- R06 derivative and real-valuedness on all three intervals;
- G04/G08 regression;
- `SingularMatrixResult` serialization and nonsingular inverse control;
- preservation of trigonometric identities and exact values;
- parser safety and malformed-input behaviour.

### 9B. Full test suites

Run, using the benchmark's pinned environments and current checked-out code:

1. The project's complete test suite (all existing tests, including the reported hundreds of StepSolver tests).
2. Core benchmark — all 72 cases.
3. V2 Stress benchmark — all 141 cases.
4. Hard & Adversarial benchmark — all 89 cases.
5. Engineering probes, repeatability checks, and reference validation.

Do not infer Core 72 success from the aggregate 141 score alone; report its 72-case subset or run the dedicated Core suite as well. Do not merge the 72, 141, and 89 case counts or average the three percentages into a misleading single result.

### 9C. Required acceptance targets

**Core 72**
- Target: 72/72 strictly correct, no runtime errors, no unsupported cases, no serialization `unknown` results.

**V2 Stress 141**
- Target: 141/141 strictly correct, zero invalid answers, zero runtime errors, zero unsupported operations.
- G1 PASS: C15 must be empty over the real domain.
- G2 PASS: no fabricated, invalid, or self-contradicting derivations.
- G3 PASS: untrusted-input canary rejected safely.
- G4 PASS: MIT licence remains valid.

**Hard & Adversarial 89**
- Target: 89/89 strictly correct, including R06.
- T06 is represented as a structured singular-matrix result, not `UnexpectedResultType`.
- U01–U07 are constructed natively; no per-case adapter overrides.
- G1/G2/G3/G4 PASS.

**All suites**
- No regression on cases that passed before this final pass.
- Zero known first-class result types serialized as `unknown` or rejected as `UnexpectedResultType`.
- Zero case-specific ODE adapter overrides.
- Overall adapter overrides at or below the existing 2% threshold; report every remaining override and its justification.
- No test/reference/scoring manipulation.

If a suite cannot reach its target, do not conceal it. Report exact failing IDs, raw outcome, why it remains, and whether it is a solver defect, adapter defect, judge defect, or external infrastructure issue. Do not declare the release gate complete.

---

## 10. Final report and handoff

Create `FINAL_STABILISATION_REPORT.md` in the repository containing:

1. Starting commit SHA and final commit SHA.
2. Working-tree status before and after; list all changed files.
3. Root cause for each issue, not just the code change.
4. Fix summary mapped to C10, C14, C15, L08, K03, K08–K11, J05, J06, R06, T06, and U01–U07.
5. New tests added and exact commands executed.
6. Full test-suite results.
7. Separate Core 72, V2 141, and Hard 89 result tables (strict correctness, coverage, status counts, derivation availability/mean, hard gates, adapter overrides, performance).
8. Before/after comparison against the supplied baseline commit `d965b46ee2fc9a3c0e742cdcdd4b1a4de89c9b3d` where comparison is valid and hardware/configuration matches.
9. A case-level table for every prior failure showing old status -> new status.
10. Any remaining judge limitations or manual-review flags, with independent mathematical evidence.
11. Confirmation that parser safety, trigonometric cases, exact arithmetic, and derivation integrity were preserved.
12. Final release decision: `READY`, `READY WITH EXPLICIT EXTERNAL JUDGE CAVEAT`, or `NOT READY`, justified by hard-gate evidence.

Preserve raw benchmark outputs and logs. Do not include only screenshots or a single headline score.

---

## 11. Final instruction

This is the final closure pass. **Implement the fixes, run the tests, and produce the report in this same task.** Do not create Prompt 13, propose another broad rewrite, or leave known serialization failures as “future work.” Focus on the small set of remaining defects and protect everything that is already working.

The job is done only when the code, public API, worker adapters, and applicable judge agree on the correct mathematical result—and the three benchmark suites provide reproducible evidence for that conclusion.
