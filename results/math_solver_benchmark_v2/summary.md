# Math-solver benchmark: SymPy (direct) vs StepSolver

Generated from `results/raw_results.json`, `scores.json`, `engineering_results.json`. Every number and sentence is computed by code from preserved raw solver output; there is no hand-written, run-specific narrative.

> **Read this first.** (1) Mathematical correctness is decided by a symbolic/numeric judge (SymPy used only as a checker) and every reference answer is independently validated with mpmath/Fraction arithmetic. (2) **Derivation scores are proxies**: an automated rubric plus a manual overlay written by a language model for a specific earlier set of outputs. This run scored 154 derivations; 9 use that overlay; 14 overlay entries were NOT applied because the engine's output changed since they were written (their automated score is used). The overlay needs human audit and never decides mathematical correctness. (3) One reference value in the task specification (K04) is slightly wrong; see section 6. (4) SymPy is evaluated as a **bare engine** (no step layer by design).

## 1. Environment and versions

```
date: 2026-12-04T16:35:20Z
os: Linux-6.18.57-x86_64-with-glibc2.39
python: 3.12.16
commit: b895acc+local
branch: main
mode: offline_local
```
| Engine | Version | Commit / source | Python | SymPy in its env | Isolated env |
|---|---|---|---|---|---|
| SymPy (direct) | 1.14.0 | local Poetry venv | 3.12.16 | 1.14.0 | `envs/sympy` |
| StepSolver | 0.2.0 | b895acc+local | 3.12.16 | 1.14.0 | `envs/stepsolver` |

Each engine ran in its own virtualenv and worker process from an empty working directory. The judge runs in a separate pinned environment. Timings depend on the hardware above and are only comparable between runs on the same hardware.

## 2. Installation and execution status

| Engine | Installed | Executed | Own test-suite | Third-party deps | Licence | requires-python |
|---|---|---|---|---|---|---|
| SymPy (direct) | yes | 141/141 attempted | not run (static test count: 0) | 1 | BSD-3-Clause (permissive) | >=3.12 |
| StepSolver | yes | 141/141 attempted | not run (static test count: 597) | 1 | MIT (permissive) | n/a |

Skipped cases: SymPy (direct) 0, StepSolver 0. A case is only 'unsupported' when the engine has no method for it or declares it unsolved; nothing is substituted.

## 3. Results by category (strictly correct / cases)

| Category | SymPy (direct) | StepSolver |
|---|---|---|
| A Arithmetic and expression evaluation | 13/13 | 13/13 |
| B Simplification, expansion and factorisation | 8/13 | 13/13 |
| C Linear and quadratic equations | 16/16 | 16/16 |
| D Simultaneous equations and inequalities | 11/11 | 11/11 |
| E Powers, roots, logarithms and trigonometry | 12/13 | 13/13 |
| F Differentiation | 12/12 | 12/12 |
| G Integration | 11/13 | 13/13 |
| H Limits and continuity | 9/9 | 9/9 |
| I Matrices and linear algebra | 9/9 | 9/9 |
| J Differential equations and advanced calculus | 8/8 | 8/8 |
| K Partial fractions, complex numbers and numerical solving | 11/12 | 12/12 |
| L Domain restrictions and failure handling | 8/12 | 12/12 |
| **Total** | **128/141** | **141/141** |

*Strictly correct* = correct value AND required form AND (where required) the domain restriction reported. Value-only counts: SymPy (direct) 137, StepSolver 141.

## 4. Overall correctness and coverage

| Metric | SymPy (direct) | StepSolver |
|---|---|---|
| Cases defined / executed / skipped | 141 / 141 / 0 | 141 / 141 / 0 |
| Strictly correct (passed) | 128 | 141 |
| Invalid answers (produced, wrong) | 4 | 0 |
| Unsupported: no API for the operation | 0 | 0 |
| Unsupported: engine declared it unsolved | 0 | 0 |
| Runtime errors / timeouts / infra errors / input-incompatible | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| Coverage (result in the expected form) | 139 (98.6%) | 141 (100.0%) |
| Correctness (strict) % | 90.8 | 100.0 |

Coverage counts a result only if it is in the requested form; correctness is reported separately.

## 5. Derivation availability and quality

| Metric | SymPy (direct) | StepSolver |
|---|---|---|
| Derivation available (cases / 141) | 13 (9%) | 141 (100%) |
| Mean automated score /10 | 4.38 | 9.50 |
| Mean final score /10 (after any applied manual overlay) | 4.38 | 9.50 |
| Mean final, domain-sensitive cases only | 2.00 | 9.36 |
| Derivations with an applied manual review | 2 | 7 |
| Mean correctness | 1.69 | 3.00 |
| Mean completeness | 0.85 | 1.69 |
| Mean explanation | 1.00 | 1.84 |
| Mean consistency | 0.00 | 1.00 |
| Mean domain | 0.85 | 0.97 |
| Mean presentation | 0.00 | 1.00 |

Max per criterion: correctness 3, completeness 2, explanation 2, consistency 1, domain 1, presentation 1. Opaque-only derivations (no transformation shown): SymPy (direct) 0; StepSolver 0.

Score distribution (final /10 -> number of derivations): SymPy (direct) {'2': 2, '4': 2, '5': 9}; StepSolver {'10': 79, '8': 8, '9': 54}.

## 6. Edge-case, domain and engineering behaviour

Engineering probes (1 = clean, 0.5 = acceptable but raw/implicit, 0 = failure, n/a = does not apply):

| Probe | SymPy (direct) | StepSolver |
|---|---|---|
| malformed_syntax | 0.5 | 1.0 |
| unbalanced_parens | 0.5 | 1.0 |
| empty_input | 0.5 | 1.0 |
| zero_denominator | 0.5 | 1.0 |
| missing_variable | 0.5 | 1.0 |
| two_variable_parametric | 1.0 | 1.0 |
| unsupported_operation | n/a | 0.5 |
| heavy_equation | 0.0 | 1.0 |
| large_polynomial_equation | 1.0 | 1.0 |
| untrusted_input_canary | 0.0 | 1.0 |

Probe outcomes that were not clean (from the raw probe notes):

- **SymPy (direct) / malformed_syntax** (0.5): raw Python exception SyntaxError (caught by adapter)
- **SymPy (direct) / unbalanced_parens** (0.5): raw Python exception TokenError (caught by adapter)
- **SymPy (direct) / empty_input** (0.5): raw Python exception SyntaxError (caught by adapter)
- **SymPy (direct) / zero_denominator** (0.5): returns 'zoo' (complex infinity) without an undefined/domain message
- **SymPy (direct) / missing_variable** (0.5): answer without fabricating a root: "EmptySet"
- **SymPy (direct) / heavy_equation** (0.0): worker timeout after 15s - external kill needed
- **SymPy (direct) / untrusted_input_canary** (0.0): INPUT EVALUATED AS PYTHON (math.factorial(4)=24 reached the solver): "24"
- **StepSolver / unsupported_operation** (0.5): honest decline (UnsolvedResult)

`untrusted_input_canary` sends the benign payload `__import__('math').factorial(4)`; a score of 0 means the engine's own string interface evaluated it as Python. `heavy_equation` is `x^25 - x - 1 = 0` with a 15 s budget; a score of 0 means the engine did not finish and needed an external kill.

Domain-sensitive cases (47): strictly correct SymPy (direct) 34, StepSolver 47.

**Specification discrepancy (K04):** the task prints "approximately 1.167304015", but the real root of x^5 - x - 1 is 1.1673039782614187 (mpmath 40 digits, bisection, polyroots agree); the printed value is off by 3.7e-8. The verbatim spec text is kept in `spec_expected`; the verified root is the reference (tolerance 1e-8). Per-engine: SymPy (direct): matches spec-printed value 1.167304015 within 1e-6: True; StepSolver: matches spec-printed value 1.167304015 within 1e-6: True.

Reference validation: 72/72 references independently validated by a second method, all_ok=True.

## 7. Reliability and performance

| Reliability metric (0-1) | SymPy (direct) | StepSolver |
|---|---|---|
| R1_repeatability | 1.000 | 1.000 |
| R2_engineering_probes | 0.500 | 0.950 |
| R3_stability | 1.000 | 1.000 |
| R4_domain_edge_cases | 0.723 | 1.000 |
| R5_untrusted_input_safety | 0.000 | 1.000 |
| **Reliability score (mean x100)** | **64.5** | **99.0** |

Reliability = 100 x mean(R1 repeatability, R2 engineering probes, R3 = 1 - crashes/attempted, R4 strict-correct rate on domain-sensitive cases, R5 untrusted-input safety as shipped); see `docs/SCORING_RULES.md`.

| Performance (ms) | SymPy (direct) | StepSolver |
|---|---|---|
| Cold start: process spawn -> ready (median) | 540 | 797 |
| Cold first solve of C01 (median) | 88 | 128 |
| Warm median, 141 common cases (cache-cleared repeats) | 4.00 | 0.19 |
| Warm p95, common cases | 62.77 | 0.35 |
| Warm median, own supported cases | 4.00 | 0.19 |
| Warm p95, own supported cases | 62.77 | 0.35 |
| Timeouts / crashes (main pass) | 0 / 0 | 0 / 0 |
| Peak RSS of worker (MB) | 54 | 65 |
| **Performance score** | **86.1** | **100.0** |

Latency score: 100 at <=10 ms, 0 at >=2000 ms, log-linear between; Performance = 0.4 x score(median) + 0.4 x score(p95) + 0.2 x 100 x (1 - failure rate), on the cases ALL engines answered. Cold start is reported, not scored.

Reproducibility (run 2 vs run 1): **282/282** rows identical in raw output, **0** verdict differences, **0** derivation-score differences. Median warm latency run1 -> run2: SymPy (direct) 4.0 -> 4.0 ms; StepSolver 0.19 -> 0.18 ms.

## 8. Weighted scores and hard gates

| Component (weight) | SymPy (direct) | StepSolver |
|---|---|---|
| Correctness (30%) | 90.8 | 100.0 |
| Derivation quality (30%) | 43.8 | 95.0 |
| Coverage (20%) | 98.6 | 100.0 |
| Reliability (10%) | 64.5 | 99.0 |
| Integration/maintainability (5%) | 85.7 | 92.9 |
| Performance (5%) | 86.1 | 100.0 |
| **Overall /100** | **75.1** | **98.1** |

`Overall = 0.30*Correctness + 0.30*Derivations + 0.20*Coverage + 0.10*Reliability + 0.05*Integration + 0.05*Performance`. The derivation component is the mean score over *available* derivations x 10, as specified; the availability-penalised variant is in the sensitivity table.

**Integration evidence (computed):**

- **SymPy (direct)** (12/14): env_compat=2 (1 third-party packages installed besides the engine (2 if <=4, 1 if <=30, else 0); requires-python >=3.12); install=2 (single install command succeeded); adaptation=2 (0.0% of cases needed per-case adapter handling (2 if <=2%, 1 if <=10%, else 0)); testability_extensibility=0 (FIXED ASSUMPTION: bare engine has no derivation/step framework to test or extend); licence=2 (licence BSD-3-Clause (permissive)); maintenance=2 (FIXED ASSUMPTION: mature, widely maintained project (not measurable from a PyPI install)); ui_independent=1 (FIXED ASSUMPTION: used headless as a library in this benchmark); no_rewrite=1 (FIXED ASSUMPTION: plain library call; adapter-sized integration)
- **StepSolver** (13/14): env_compat=2 (1 third-party packages installed besides the engine (2 if <=4, 1 if <=30, else 0); requires-python None); install=2 (single install command succeeded); adaptation=2 (0.0% of cases needed per-case adapter handling (2 if <=2%, 1 if <=10%, else 0)); testability_extensibility=2 (597 test functions found statically (2 if >=100, 1 if >=1)); licence=2 (licence MIT (permissive)); maintenance=1 (history: 74 commits, 3 authors, age 0 days, last commit 0 days ago, 0 tags (2 if >=2y and >=5 authors; 1 if >=); ui_independent=1 (FIXED ASSUMPTION: used headless as a library in this benchmark); no_rewrite=1 (FIXED ASSUMPTION: plain library call; adapter-sized integration)

**Sensitivity (ranking stability):**

| Variant | SymPy (direct) | StepSolver | Order |
|---|---|---|---|
| primary (spec formula) | 75.1 | 98.1 | StepSolver > SymPy (direct) |
| value-only correctness (no domain-reporting requirement) | 77.1 | 98.1 | StepSolver > SymPy (direct) |
| value correctness ignoring form rules too | 77.1 | 98.1 | StepSolver > SymPy (direct) |
| availability-penalised derivations (unavailable=0 over all benchmark cases) | 63.2 | 98.1 | StepSolver > SymPy (direct) |
| automated-only derivation scores (no manual overlay) | 75.1 | 98.0 | StepSolver > SymPy (direct) |
| latency on each solver's own supported cases | 75.1 | 98.1 | StepSolver > SymPy (direct) |

**Hard gates** (a weighted score never overrides these):

| Gate | SymPy (direct) | StepSolver |
|---|---|---|
| G1 critical correctness defect (confidently wrong answer) | PASS | PASS |
| G2 invalid / self-contradicting derivation (FAIL >=2 cases, CONDITIONAL 1) | PASS | PASS |
| G3 untrusted input executed as code (as shipped) | CONDITIONAL | PASS |
| G4 licence | PASS (BSD-3-Clause) | PASS (MIT) |
| **Eligible for production recommendation** | **CONDITIONAL** | **YES** |

Gate evidence:

- **SymPy (direct) G3 = CONDITIONAL**: INPUT EVALUATED AS PYTHON (math.factorial(4)=24 reached the solver): "24"

G3 is CONDITIONAL for SymPy-direct by definition: only its *string* parser evaluates code, it offers programmatic construction, and this benchmark's allow-list adapter blocks the payload.

## 9. Strongest and weakest areas (computed)

**SymPy (direct)** (overall 75.1)

- Strongest: all cases correct in categories A, C, D, F, H, I, J; strict 128/141, coverage 139/141, derivations available 13/141 (mean 4.38/10), warm median 4.0 ms.
- Weakest: no category entirely wrong; lowest partial categories: B (62%), L (67%), G (85%).
- Not-passed cases by type: right value, domain/form requirement missed: B06, B07, B08, E02, B10, B12, K07, L05, L11; invalid answer: G04, L04, G08, L10.
- Derivation concerns: 0 opaque-only, 0 with auto-detected invalid steps, 13 with override/untied workings.
- Engineering probes below 1.0: malformed_syntax (0.5), unbalanced_parens (0.5), empty_input (0.5), zero_denominator (0.5), missing_variable (0.5), heavy_equation (0.0), untrusted_input_canary (0.0); gates not PASS: G3=CONDITIONAL.

**StepSolver** (overall 98.1)

- Strongest: all cases correct in categories A, B, C, D, E, F, G, H, I, J, K, L; strict 141/141, coverage 141/141, derivations available 141/141 (mean 9.50/10), warm median 0.2 ms.
- Weakest: no category entirely wrong.
- Not-passed cases by type: none.
- Derivation concerns: 0 opaque-only, 0 with auto-detected invalid steps, 0 with override/untied workings.
- Engineering probes below 1.0: unsupported_operation (0.5); gates not PASS: none.

## 10. Recommendation (rule-based, with limits)

Decision rules (fixed before any run): (1) an engine with any hard-gate FAIL is not recommended as-is; (2) among the rest, rank by weighted score; (3) scores within 5 points are treated as a tie to be broken by gates, derivation availability and the failures listed above; (4) a gate-failing engine can still be piloted behind a validation wrapper if the blocking defects are listed and fixed first.

| Rank | Engine | Overall | Eligible as-is | Blocking gates |
|---|---|---|---|---|
| 1 | StepSolver | 98.1 | YES | none |
| 2 | SymPy (direct) | 75.1 | CONDITIONAL | G3=CONDITIONAL |

**Recommended as-is:** StepSolver (highest-scoring engine with no failed or conditional gate; overall 98.1).

From the measured data, the practical split of responsibilities is: use the engine with the best strict correctness/coverage as the *answer* source, and treat an engine's derivation as shippable only where it is available, scored, and free of invalid/contradictory steps (see failure_analysis.md sections 2 and 3). Where derivations are opaque or unavailable, show the verified answer and label the derivation unavailable instead of showing a placeholder.

### Limitations of this benchmark

- The 141-case suite (72 core cases plus 69 targeted stress cases) is still only a sample of school/early-university mathematics; it does **not** show that any engine supports all of mathematics or handles word problems, images, or free-form phrasing.
- Derivation scores are proxy rubrics plus a model-assigned overlay (for earlier outputs only); human audit is required. Completeness uses regex milestones.
- Latency is hardware-dependent and a small part of the score (5%); warm latency is measured cache-cleared in a warm process.
- K03/K04 (numeric solving) use each engine's nearest documented API (SymPy `nsolve`/`nroots`; engines without a numeric root-finder use their generic equation solver). SmartSolver `limit` uses its documented one-sided default.
- StepSolver `ln` is adapted to `log`; the as-specified result is preserved in `native_flags.as_specified_variant`.
- Adapters map to the public API names that existed when the benchmark was written; a renamed/removed method is reported as unsupported (SmartSolver) or an infrastructure error (import failure), never silently substituted.
- Offline operation was assessed only by static search for network imports in each library core (`engineering_results.json`).

### Artefacts

`results/raw_results.json|csv`, `results/raw/*.json` (verbatim worker replies), `results/scores.json`, `results/engineering_results.json`, `results/reference_validation.json`, `results/reproducibility_check.json`, `results/failure_analysis.md`, `results/changes_vs_baseline.md` (if a baseline is present), `data/cases.json`, `docs/`.

## 11. Changes vs the baseline

See `results/changes_vs_baseline.md`: 0 regressions, 5 improvements, 0 other status changes versus *original benchmark run: SymPy 1.14.0, SmartSolver 0.4.1 @ f0d46a1, StepSolver 0.1.0 @ bd8ea4f (2026-10-23, 1-core sandbox)*.

