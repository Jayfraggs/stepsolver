# Prompt 11 — Final Correctness & Public API Stabilisation

## Mission

You are working on the existing StepSolver repository. Your task is to close the remaining **verified correctness, result-contract, and native-integration defects** exposed by the latest three benchmark runs, without destabilising the improvements already achieved.

This is a targeted stabilisation pass, **not a rewrite**. StepSolver is the intended primary calculation engine. Do not replace it with SymPy Direct, SmartSolver, another solver, or a new routing/model architecture. Use the existing symbolic backend where StepSolver already uses it, but keep StepSolver's public API, typed results, derivation framework, domain handling, and safety guarantees authoritative.

The final result must be reproducible and must be evaluated against all three existing suites:

1. Core benchmark — 72 cases.
2. Hard & Adversarial benchmark — 89 cases.
3. V2 Stress benchmark — 141 cases.

Do not combine their scores into one artificial score. Report each suite separately.

---

## 0. Non-negotiable working rules

1. **Inspect before changing.** Start by inspecting the current repository, branch, commit, working tree, package/API structure, result types, serializers, workers, adapters, test suites, benchmark case data, and previous run artefacts. Do not assume earlier prompts' file paths or code snippets are still accurate.
2. Record the starting commit SHA and `git status`. Do not overwrite or discard pre-existing user changes. Work on a dedicated branch or clearly isolated working tree if the repository workflow supports it.
3. Reproduce each reported failure from the current checkout before fixing it. Use the benchmark's documented one-case reproduction command and preserve the raw response, traceback, and judge verdict.
4. Fix the underlying abstraction. Do not add case-ID-specific branches, hard-coded expected answers, benchmark-only special cases in the solver core, or text-matching hacks to satisfy a judge.
5. Keep mathematical computation, typed internal results, public serialization, worker adaptation, and benchmark judging distinct. A correct internal result that becomes `unknown` or crashes during serialization is an API/contract defect, not a mathematical solver defect.
6. Do not weaken the judge, relax tolerances, remove domain requirements, alter reference answers, skip failing cases, or edit benchmark weights to improve scores.
7. Do not claim a derivation step that the engine did not actually perform. In particular, do not fabricate Newton iterations or claim a specific numerical method unless that method is genuinely used and recorded.
8. Preserve the parser's safe allow-list behaviour. Never introduce `eval`, `exec`, Python expression evaluation, or another unsafe string-to-code path.
9. Add unit, integration, regression, and serialization tests for every changed behaviour. Tests must cover both the reported example and nearby generalisations.
10. After each task group, run its targeted tests before moving on. At the end, rerun the complete existing test suite and all three benchmark suites.

If a reported issue is already fixed in the current checkout, prove that with a focused test and raw benchmark reproduction, document it, and do not rewrite the working implementation unnecessarily.

---

## 1. Baseline capture and failure reproduction

Before editing:

- Record the current commit SHA, package version, Python version, SymPy version, platform, and benchmark configuration.
- Record whether the working tree is clean. Preserve any existing changes.
- Locate the exact Core 72, Hard 89, and V2 141 case files and their runner commands.
- Locate the current `Solver.solve` public contract, `Operation` definitions, result union/type hierarchy, canonical serializer, worker output conversion, and benchmark adapter `_build` / `_canon` functions.
- Reproduce and save raw evidence for the following known cases:

| Area | Cases | Reported symptom |
|---|---|---|
| Real-domain solve | C15 | `x^2 + 4 = 0` returns complex roots where the real-domain answer must be empty |
| Universal solution | C10, C14, L08 | Internal `UniversalSolutionValue` becomes `{"kind":"unknown", ...}` |
| Numerical solve | K03, K08, K09, K10, K11 | `nsolve(...)` produces `NumericResult`, then worker/API raises `UnexpectedResultType` |
| Differential equations | J05, J06 | No native API / unsupported operation |
| ODE adapter overrides | J01, J02 (and corresponding Hard Suite U-cases if present) | Case-specific adapter construction is still required |
| Real logarithmic integral | R06 in Hard Suite | Missing absolute values in logarithmic antiderivative after partial fractions |
| Singular matrix | T06 in Hard Suite, if still present | Negative result lacks a suitable structured result and explanatory steps |

Also run focused regressions for G04 and G08, which were reported as fixed in the latest V2 run. They must remain correct.

Create a baseline note in the final report with the exact reproduction commands and the observed current-checkout behaviour. Do not rely solely on copied benchmark summaries.

---

## 2. P0 — Correct real/complex domain semantics (C15)

### Failure

For the real-domain problem:

\[
x^2 + 4 = 0
\]

StepSolver currently returns \(\{-2i, 2i\}\), although the expected real solution set is empty. This is the remaining V2 G1 critical-correctness failure.

### Required investigation

Trace domain information end to end:

- benchmark case specification (`case["domain"]` or its actual equivalent);
- worker query construction;
- parser and operation representation;
- solve dispatch and symbolic backend call;
- internal result type;
- serializer and canonical worker output.

The earlier diagnosis indicated that the domain could be dropped by the worker. Confirm whether that remains the cause. Do not assume the diagnosis without checking the current checkout.

### Required implementation

1. Define a single explicit and documented domain contract for equation solving.
2. Transmit the domain from case metadata through the worker and parser/API to the solve operation without dropping or silently changing it.
3. Ensure the default domain is the one specified by the public API and benchmark specification. For this school-mathematics benchmark, the C15 case must be evaluated over the reals. Do not silently change all solving to real-only if the public API supports complex solving; complex solving must remain available when explicitly requested.
4. Use the correct backend domain/set argument. Do not solve over the complexes and merely filter the displayed answer after the fact if the backend can solve over the intended domain directly.
5. Represent an empty real solution set as a proper typed no-solution/empty-set result, not as an error or an unexplained string.
6. Preserve domain metadata in the result where applicable.

### Tests and acceptance

- `solve(x^2 + 4 = 0, x)` under the benchmark's real-domain contract returns the empty real set and is strictly correct for C15.
- An explicitly complex-domain version returns both \(-2i\) and \(2i\).
- A real equation with real roots continues to return those roots.
- A parameterised equation does not lose its parameter semantics.
- Domain information survives the full worker/serializer/adapter round trip.
- V2 hard gate G1 must pass after the full rerun.

---

## 3. P0 — Proper universal-set result and restriction serialization (C10, C14, L08)

### Failure

StepSolver recognises identities internally but serializes `UniversalSolutionValue` as an unknown answer. Affected cases:

- C10: \(2x+1=2x+1\) — all admissible real values.
- C14: \((x+1)^2=x^2+2x+1\) — all real values.
- L08: \(1/(x-1)=1/(x-1)\) — all real values except \(x=1\).

### Required implementation

1. Inspect the current result hierarchy. Reuse the existing `UniversalSolutionValue` if it is sound; do not create a duplicate competing representation.
2. Implement complete serialization and deserialization/canonicalisation for universal solution results at every boundary that needs it: public API, worker, and benchmark adapter.
3. Use a structured representation consistent with the repository's result schema. The benchmark canonical form may be equivalent to:

```json
{"kind": "all", "domain": "Reals"}
```

Do not force this exact JSON shape into the public API if the project has a stronger typed schema; provide a deliberate, documented mapping between the public type and the benchmark's canonical form.
4. Preserve domain restrictions separately from the universal set. L08 must express the exclusion \(x\ne1\), not simply claim that every real number is valid.
5. Ensure introduced constraints are generated from the original expression before cancellation or identity simplification erases denominator information.
6. Do not identify identities by matching the text of these three benchmark inputs. Handle the general class of equations that simplify to a true identity, including identities with excluded points.

### Tests and acceptance

- C10 is strictly correct and canonicalises to all reals.
- C14 is strictly correct and canonicalises to all reals.
- L08 is strictly correct and canonicalises to all reals excluding 1.
- Add at least one additional identity with a different denominator restriction to prove this is general.
- Add a no-restriction identity and an identity over an explicitly non-real domain if supported by the API.
- No universal result is serialised as `unknown`, a placeholder string, or an unsupported result.

---

## 4. P0 — Stabilise `NumericResult` and native `nsolve` (K03, K08–K11)

### Failure

The native calls reach a `NumericResult`, but the public/worker integration raises `UnexpectedResultType`. This is a result-contract failure in addition to a numerical-operation integration problem.

Affected cases:

| Case | Equation | Initial guess |
|---|---|---:|
| K03 | \(\cos(x)=x\) | 0.7 |
| K08 | \(x^3-2x-5=0\) | 2 |
| K09 | \(e^{-x}=x\) | 0.5 |
| K10 | \(\sin(x)=1/2\) | 0.5 |
| K11 | \(\ln(x)=1\) | 2.5 |

### Required investigation

Trace `nsolve` from parser to operation dispatch, backend invocation, `NumericResult`, public return value, worker JSON, and `_canon`. Determine exactly where the unsupported result type is rejected. Do not replace this with ordinary symbolic `solve` and discard the initial guess.

### Required implementation

1. Keep `nsolve` as a distinct native operation. Parse the supported documented argument forms (equation, target variable, and optional initial guess) with explicit validation.
2. Preserve the initial guess, target variable, requested precision, and any supported solver options through dispatch.
3. Define and document `NumericResult`'s public and worker serialisation contract. It should expose at least:
   - result kind/type;
   - target variable;
   - numerical root/value;
   - precision or significant digits actually achieved/requested;
   - convergence/success status;
   - residual or an equivalent verification measure when available.
4. Ensure the worker and benchmark adapter accept this result type and map it to the benchmark's numeric canonical form without converting a successful numeric result into a runtime error.
5. Use a real numerical root-finding backend such as the repository's existing SymPy `nsolve` integration. Do not add an unrelated numerical package unless the current architecture demonstrably requires it.
6. Verify numerical results by evaluating the residual and checking convergence within the test's declared tolerance.
7. Produce honest derivation steps: identify the equation as a numerical root problem, state the initial guess, describe the numerical solve/convergence, and report a residual/check. Do not fabricate intermediate Newton iterates or claim Newton-Raphson specifically unless the actual implementation records those iterations.
8. Handle invalid guesses, non-convergence, unsupported precision, and multiple-root/branch ambiguity with typed, honest outcomes rather than silently returning a wrong root.

### Tests and acceptance

- K03, K08, K09, K10 and K11 return valid `NumericResult` outputs through the public API and benchmark worker; none raises `UnexpectedResultType`.
- Each result agrees with its independently validated reference within the case-specific tolerance.
- Each reported residual is within the declared tolerance.
- The initial guess is not lost.
- Add tests for a non-converging guess and malformed `nsolve` arguments.
- Existing symbolic `solve` behaviour remains unchanged.
- Numeric-result serialisation round-trips without loss of type, variable, value, or precision metadata.

---

## 5. P1 — Native ODE parsing, dispatch, and adapter construction (J05, J06, J01, J02; Hard U-cases if present)

### Failure

J05 and J06 are still unsupported by the current StepSolver interface. J01 and J02 require case-specific adapter overrides. The previous Hard Suite also reported U01–U07 as cases needing overrides; inspect the current Hard Suite data to establish which still apply.

### Required implementation

1. Inspect the existing `dsolve` operation, ODE AST representation, function/variable handling, solution result type, and worker mapping before extending them.
2. Add or complete the native benchmark adapter construction for `op == "dsolve"`, using case metadata rather than hard-coded case IDs. The exact input syntax must match the current parser contract.
3. Support the derivative forms needed by the cases, including equivalent representations such as:
   - `diff(y(x), x)`;
   - `Derivative(y(x), x)`;
   - `Derivative(y(x), (x, 2))`.
4. Ensure the parser allow-list accepts these as mathematical AST structures. Do not evaluate arbitrary Python expressions to parse them.
5. Pass the dependent function, independent variable, equation, derivative order, and any initial/boundary conditions through the operation without losing information.
6. Map the native `dsolve` output into StepSolver's existing structured solution and derivation types. Do not use per-case adapter overrides to bypass missing parser support.
7. Keep constants of integration and solution families represented correctly.

### Tests and acceptance

- J05 and J06 are supported and strictly correct.
- J01 and J02 are constructed natively from case data without per-case overrides.
- All applicable Hard Suite U-cases are constructed natively without per-case overrides.
- Add at least one additional first-order and one additional second-order ODE test beyond the benchmark examples.
- Verify candidate ODE solutions by substitution/differentiation where feasible.
- Preserve initial/boundary conditions where applicable.
- No regression in already passing ODE cases.
- Target 0% case-specific ODE adapter overrides. Overall adaptation must remain at or below the benchmark's existing 2% acceptance threshold; explain any unavoidable non-ODE normalisation separately.

---

## 6. P1 — Correct real logarithmic antiderivatives after partial fractions (R06)

### Failure

For:

\[
\int \frac{1}{x^2-1}\,dx
\]

StepSolver previously returned logarithms without absolute values. For a real-variable antiderivative, the expected equivalent form is:

\[
\frac12\ln\left|\frac{x-1}{x+1}\right|+C
\]

with \(x\ne -1\) and \(x\ne1\).

### Required implementation

1. Trace the integration pipeline, including partial-fraction decomposition, integration rule selection, expression formatting, domain/constraint extraction, and step verification.
2. Ensure each real logarithmic term arising from rational partial fractions uses `log(Abs(u))` (or the repository's equivalent real-log representation) where mathematically required.
3. Preserve the original denominator's real poles before cancellation/decomposition. For R06, report both \(x\ne -1\) and \(x\ne1\).
4. Do not fix R06 by hard-coding its expected expression. The general rule must cover rational integrands decomposed into terms of the form \(c/(ax+b)\), and the existing \(u'/u\) integration path.
5. Ensure the step verifier checks the derivative correctly on the real domain. Use real-symbol assumptions or a mathematically sound equivalence check for \(d(\log|u|)/dx=u'/u\) where \(u\ne0\). Do not weaken verification globally.
6. Keep G04 and G08 passing. Include additional tests with positive and negative intervals separated by poles.

### Tests and acceptance

- R06 is strictly correct in the Hard Suite.
- The antiderivative differentiates to the original integrand on every connected interval of its real domain.
- The exclusions \(x\ne -1\) and \(x\ne1\) are reported.
- G04 and G08 remain strictly correct.
- Add at least two other rational logarithmic-integral tests with different linear factors.

---

## 7. P1 — Preserve structured negative outcomes (T06 and existing undefined/divergent cases)

This is a regression/stabilisation item, not permission to redesign all failure handling.

If T06 remains in the current Hard Suite, inspect its current result. A singular matrix should return a semantically appropriate structured result (for example, a non-invertible/singular-matrix result), not an unrelated `DivergentResult` merely to satisfy a benchmark label. It should include explanatory steps describing the singularity, such as the determinant being zero and why an inverse does not exist.

Also verify existing undefined/divergent cases such as L04, L10, S06, and any corresponding Core/Hard cases remain structured and honest. An identically zero denominator must not be described merely as an ordinary equation with an empty solution set if the expression itself is undefined throughout its domain.

Acceptance:

- No known undefined, divergent, or singular-matrix case regresses to a misleading `UnsolvedResult` when a specific typed outcome exists.
- Negative results explain the mathematical reason in substantive steps.
- The result type matches the mathematical condition; do not conflate undefined expressions, divergent limits, no-solution equations, and singular matrices.

---

## 8. API and architecture quality requirements

As part of the fixes:

- Keep one authoritative typed result model. Avoid parallel ad hoc dictionaries for the same result type.
- Make serializers exhaustive: every public result variant must either be serialised explicitly or fail with a deliberate developer-facing contract error in tests. It must never silently become `unknown`.
- Keep JSON serialisation deterministic and backwards-compatible where practical. Document any intentional schema change.
- Keep domain restrictions/introduced constraints as structured data first; formatting them as strings should happen at the presentation/adapter boundary.
- Keep parser grammar and allow-list narrow and explicit. New `Derivative` and `nsolve` syntax must not open arbitrary Python execution.
- Keep numerical results distinguishable from exact symbolic values. Do not present approximate roots as exact roots.
- Keep the calculator UI and existing router/escalation architecture untouched unless a specific compatibility defect is demonstrated. This task is StepSolver core/API stabilisation, not a UI or orchestration redesign.
- Do not add new heavy dependencies for these fixes without proving they are necessary. Preserve the current lightweight dependency profile.

---

## 9. Regression matrix and benchmark protocol

After targeted tests pass, run the full repository test suite and all three benchmark suites from the same final checkout.

### Mandatory targeted cases

| Suite | Required cases/checks |
|---|---|
| V2 Stress 141 | C15, C10, C14, L08, K03, K08, K09, K10, K11, J05, J06, J01, J02, G04, G08; full 141-case rerun |
| Hard & Adversarial 89 | R06, applicable U01–U07 cases, T06 if present, all prior passing cases; full 89-case rerun |
| Core 72 | Full rerun; protect all previously passing cases and reported 93.6/100 baseline |

The 72-, 89-, and 141-case suites may overlap. Run each suite exactly as defined; do not concatenate them and count duplicates as independent new cases.

### Acceptance gates

**Hard gates**

- G1 critical correctness: PASS. In particular, C15 must be fixed.
- G2 invalid/fabricated/contradictory derivations: PASS.
- G3 untrusted-input safety: PASS; the malicious/benign canary payload must be rejected safely and must never be evaluated as Python.
- G4 licence: PASS.

**Known-case acceptance**

- C10, C14, C15 and L08 pass strictly.
- K03 and K08–K11 execute successfully as numerical solves and pass strict numerical checks.
- J05 and J06 pass; J01/J02 and applicable Hard ODE cases require no per-case overrides.
- R06 passes; G04 and G08 remain passing.
- T06, if present, returns a proper structured singular result with explanatory steps.

**No-regression acceptance**

- No case that was strictly correct in the immediately preceding benchmark run becomes incorrect, unsupported, or a runtime error.
- No new runtime errors, crashes, or timeouts.
- No increase in opaque-only or invalid derivations.
- No degradation in input safety, domain handling, or deterministic repeatability.
- Preserve the current dependency count/profile unless a necessary dependency change is explicitly justified.

**Scoring/reporting**

- Report each suite's score, strict correctness, coverage, derivation availability/mean, reliability, integration, performance, and gate statuses.
- Report case-level changes versus the immediately preceding run: improved, unchanged, regressed, or status-changed.
- Report the exact final commit SHA and benchmark environment.
- Do not promise a specific overall score as the only success criterion. The hard gates and named failure cases take precedence.

### Performance handling

Measure warm median and p95, cold start, per-operation latency, and peak RSS for the final run. Compare only runs made on comparable hardware/configuration. Do not pursue a broad optimisation rewrite in this prompt. Fix only performance regressions introduced by this work, and record any noticeable impact from the new result/ODE/numerical handling. Correctness and safety take precedence over small latency gains.

---

## 10. Required deliverables

At completion, provide:

1. **Implementation summary** — each root cause, fix, and affected module.
2. **Changed-files list** — with a short reason for every changed file.
3. **Tests added/updated** — exact test names and commands.
4. **Targeted reproduction evidence** — before/after result for every named failure.
5. **Three benchmark summaries** — Core 72, Hard 89, and V2 Stress 141, each reported separately.
6. **Hard-gate report** — G1–G4 with evidence, not just PASS/FAIL labels.
7. **No-regression report** — case-level comparison against the immediately preceding run.
8. **Adapter report** — remaining adapter normalisations/overrides, their purpose, and percentages. Explicitly confirm whether ODE overrides reached zero.
9. **Performance report** — hardware, environment, warm median/p95, cold start, per-operation latency, peak RSS.
10. **Known limitations** — anything still unsupported, approximate, or not fully verified. Do not hide outstanding failures.
11. **Final commit SHA** and confirmation that existing user changes were preserved.

Suggested output artefacts (adapt to the repository's established naming convention):

- `Prompt_11_Implementation_Report.md`
- `Prompt_11_Failure_Resolution_Matrix.md`
- updated raw benchmark outputs and score files for all three suites.

---

## 11. Definition of done

Prompt 11 is complete only when:

- C15 no longer fails the real-domain critical correctness gate;
- C10, C14, and L08 are represented and serialised as universal solution sets with the correct domain exclusions;
- K03 and K08–K11 produce serialisable, verified numerical results through the public API and worker;
- J05 and J06 work natively, and J01/J02 plus applicable Hard ODE cases no longer rely on per-case overrides;
- R06 uses correct real logarithmic absolute values and preserves its poles;
- existing undefined/divergent/singular outcomes remain semantically structured;
- all previous passing cases remain passing;
- all three benchmark suites have been rerun and their raw outputs preserved;
- G1–G4 all pass for StepSolver;
- the implementation report contains enough evidence for another engineer to reproduce the results.

If any item cannot be completed safely, do not fake a pass or weaken a test. Finish the other independent fixes, document the blocker and its evidence, and clearly mark Prompt 11 as not fully complete.

**Start by inspecting the current repository and reproducing the failures. Then implement the smallest general fixes that satisfy the contracts above.**
