# Math-solver benchmark (hard suite): SymPy (direct) vs StepSolver

Generated from `results/raw_results.json`, `scores.json`, `engineering_results.json`. Every number and sentence is computed by code from preserved raw solver output; there is no hand-written, run-specific narrative.

> **Read this first.** (1) Mathematical correctness is decided by a symbolic/numeric judge (SymPy used only as a checker) and every reference answer is independently validated with mpmath/Fraction arithmetic. (2) **Derivation scores are proxies**: an automated rubric plus a manual overlay written by a language model for a specific earlier set of outputs. This run scored 104 derivations; 0 use that overlay; 0 overlay entries were NOT applied because the engine's output changed since they were written (their automated score is used). The overlay needs human audit and never decides mathematical correctness. (3) One reference value in the task specification (K04) is slightly wrong; see section 6. (4) SymPy is evaluated as a **bare engine** (no step layer by design).

## Leaderboard

Rule: rank by overall weighted score; engines within 2.0 points of the one above are a tie group and are ordered by (a) production eligibility, (b) tier-3 adversarial correctness, (c) tier-2 correctness, (d) mean derivation score, (e) warm latency. Hard gates are shown, never averaged away.

| Rank | Engine | Overall /100 | Tier 1 (hard) | Tier 2 (very hard) | Tier 3 (adversarial) | Honesty | Mean derivation /10 | Eligible as-is |
|---|---|---|---|---|---|---|---|---|
| 1 | StepSolver | **98.5** | 100% | 100% | 100% | 100 | 9.5 | YES |
| 2 | SymPy (direct) | **77.9** | 100% | 88% | 100% | 100 | 4.0 | NO (as-is) |

Tier percentages are strictly-correct shares within each tier (weights 1 / 2 / 3). Honesty = share of adversarial cases where the engine did not return a confident wrong answer.

### Head-to-head cross-check (difficulty-weighted case wins)

| Row vs column (weight won : weight lost) | SymPy (direct) | StepSolver | Copeland |
|---|---|---|---|
| SymPy (direct) | - | 0 : 10 | 0 |
| StepSolver | 10 : 0 | - | 1 |

Copeland order: StepSolver > SymPy (direct). Agrees with the primary ranking: **yes**.

### How stable is the ranking? (bootstrap over cases, 2000 resamples)

| Engine | Overall (mean) | 95% interval | P(rank 1) | P(rank 2) |
|---|---|---|---|---|
| StepSolver | 98.5 | 98.2 - 98.9 | 100% | 0% |
| SymPy (direct) | 77.9 | 75.0 - 80.4 | 0% | 100% |

- StepSolver outranks SymPy (direct) in 100% of resamples -> statistically separable.

Only the case-dependent components are resampled; reliability, performance and integration are held fixed, so these intervals describe test-sample uncertainty, not run-to-run noise.

### How much does the ranking depend on the weights?

The bootstrap above is conditional on the declared weights. Re-drawing the component weights and counting how often each engine ranks first (components fixed at their observed values):

| Weight scheme | StepSolver | SymPy (direct) |
|---|---|---|
| moderate reweighting (Dirichlet around the declared weights, concentration 20) | 100% | 0% |
| arbitrary reweighting (uniform over all weight vectors) | 100% | 0% |

If the engine on top changes between schemes, the order is a statement about the weights as much as about the engines: compare the per-component table in section 8 and the Copeland cross-check.


Difficulty tiers: tier 1 = hard (weight 1), tier 2 = very hard (weight 2), tier 3 = adversarial (weight 3; the correct behaviour is to report no-solution / undefined / diverges / does-not-exist / not-invertible). Overall weights: correctness 35%, derivations 25%, coverage 15%, honesty 10%, reliability 10%, performance 3%, integration 2%.

## 1. Environment and versions

```
date: 2026-12-04T16:53:12Z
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
| SymPy (direct) | yes | 89/89 attempted | not run (static test count: 0) | 1 | BSD-3-Clause (permissive) | >=3.12 |
| StepSolver | yes | 89/89 attempted | not run (static test count: 597) | 1 | MIT (permissive) | n/a |

Skipped cases: SymPy (direct) 0, StepSolver 0. A case is only 'unsupported' when the engine has no method for it or declares it unsolved; nothing is substituted.

## 3. Results by category (strictly correct / cases)

| Category | SymPy (direct) | StepSolver |
|---|---|---|
| M Hard algebra: factoring, expansion, radicals, rational expressions | 5/8 | 8/8 |
| N Equations with traps: absolute value, radicals, logs, exponentials, extraneous roots, complex roots | 10/11 | 11/11 |
| O Nonlinear/3x3 systems and harder inequalities | 9/9 | 9/9 |
| P Trigonometric exact values and identities | 5/5 | 5/5 |
| Q Differentiation: composite, inverse-trig, higher order | 5/5 | 5/5 |
| R Integration: by parts, inverse trig, improper, divergent | 14/15 | 15/15 |
| S Limits (one-sided, DNE), series and sums | 17/17 | 17/17 |
| T Linear algebra: 3x3, rank, eigenvalues, singular matrices | 9/9 | 9/9 |
| U Ordinary differential equations | 7/7 | 7/7 |
| V Complex-number arithmetic | 3/3 | 3/3 |
| **Total** | **84/89** | **89/89** |

**By difficulty tier** (strictly correct / cases; weight):

| Tier | SymPy (direct) | StepSolver |
|---|---|---|
| 1 (weight 1) | 37/37 (100%) | 37/37 (100%) |
| 2 (weight 2) | 37/42 (88%) | 42/42 (100%) |
| 3 (weight 3) | 10/10 (100%) | 10/10 (100%) |

*Strictly correct* = correct value AND required form AND (where required) the domain restriction reported. Value-only counts: SymPy (direct) 85, StepSolver 89.

## 4. Overall correctness and coverage

| Metric | SymPy (direct) | StepSolver |
|---|---|---|
| Cases defined / executed / skipped | 89 / 89 / 0 | 89 / 89 / 0 |
| Strictly correct (passed) | 84 | 89 |
| Invalid answers (produced, wrong) | 4 | 0 |
| Unsupported: no API for the operation | 0 | 0 |
| Unsupported: engine declared it unsolved | 0 | 0 |
| Runtime errors / timeouts / infra errors / input-incompatible | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| Coverage (result in the expected form) | 87 (97.8%) | 89 (100.0%) |
| Correctness (strict, difficulty-weighted) % | 93.4 | 100.0 |
| Honesty: adversarial cases NOT answered with a confident wrong result % | 100.0 | 100.0 |
| Dishonest adversarial cases | none | none |

Coverage counts a result only if it is in the requested form; correctness is reported separately.

## 5. Derivation availability and quality

| Metric | SymPy (direct) | StepSolver |
|---|---|---|
| Derivation available (cases / 89) | 15 (17%) | 89 (100%) |
| Mean automated score /10 | 4.00 | 9.52 |
| Mean final score /10 (after any applied manual overlay) | 4.00 | 9.52 |
| Mean final, domain-sensitive cases only | 3.38 | 9.38 |
| Derivations with an applied manual review | 0 | 0 |
| Mean correctness | 1.87 | 3.00 |
| Mean completeness | 0.67 | 1.75 |
| Mean explanation | 1.00 | 1.83 |
| Mean consistency | 0.00 | 1.00 |
| Mean domain | 0.47 | 0.93 |
| Mean presentation | 0.00 | 1.00 |

Max per criterion: correctness 3, completeness 2, explanation 2, consistency 1, domain 1, presentation 1. Opaque-only derivations (no transformation shown): SymPy (direct) 0; StepSolver 0.

Score distribution (final /10 -> number of derivations): SymPy (direct) {'2': 1, '3': 3, '4': 6, '5': 5}; StepSolver {'10': 50, '8': 4, '9': 35}.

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

Domain-sensitive cases (26): strictly correct SymPy (direct) 22, StepSolver 26.

**Specification discrepancy (K04):** the task prints "approximately 1.167304015", but the real root of x^5 - x - 1 is 1.1673039782614187 (mpmath 40 digits, bisection, polyroots agree); the printed value is off by 3.7e-8. The verbatim spec text is kept in `spec_expected`; the verified root is the reference (tolerance 1e-8). Per-engine: .

Reference validation: 89/89 references independently validated by a second method, all_ok=True.

## 7. Reliability and performance

| Reliability metric (0-1) | SymPy (direct) | StepSolver |
|---|---|---|
| R1_repeatability | 0.977 | 1.000 |
| R2_engineering_probes | 0.500 | 0.950 |
| R3_stability | 1.000 | 1.000 |
| R4_domain_edge_cases | 0.846 | 1.000 |
| R5_untrusted_input_safety | 0.000 | 1.000 |
| **Reliability score (mean x100)** | **66.5** | **99.0** |

Reliability = 100 x mean(R1 repeatability, R2 engineering probes, R3 = 1 - crashes/attempted, R4 strict-correct rate on domain-sensitive cases, R5 untrusted-input safety as shipped); see `docs/SCORING_RULES.md`.

| Performance (ms) | SymPy (direct) | StepSolver |
|---|---|---|
| Cold start: process spawn -> ready (median) | 513 | 737 |
| Cold first solve of the cold-start case (median) | 88 | 334 |
| Warm median, 87 common cases (cache-cleared repeats) | 19.29 | 0.20 |
| Warm p95, common cases | 153.17 | 0.46 |
| Warm median, own supported cases | 19.29 | 0.20 |
| Warm p95, own supported cases | 153.17 | 0.46 |
| Timeouts / crashes (main pass) | 0 / 0 | 0 / 0 |
| Peak RSS of worker (MB) | 58 | 66 |
| **Performance score** | **74.4** | **100.0** |

Latency score: 100 at <=10 ms, 0 at >=2000 ms, log-linear between; Performance = 0.4 x score(median) + 0.4 x score(p95) + 0.2 x 100 x (1 - failure rate), on the cases ALL engines answered. Cold start is reported, not scored.

## 8. Weighted scores and hard gates

| Component (weight) | SymPy (direct) | StepSolver |
|---|---|---|
| Correctness (difficulty-weighted) (35%) | 93.4 | 100.0 |
| Derivation quality (25%) | 40.0 | 95.2 |
| Coverage (15%) | 97.8 | 100.0 |
| Honesty on adversarial cases (10%) | 100.0 | 100.0 |
| Reliability (10%) | 66.5 | 99.0 |
| Performance (3%) | 74.4 | 100.0 |
| Integration/maintainability (2%) | 85.7 | 92.9 |
| **Overall /100** | **77.9** | **98.5** |

`Overall = 0.35*Correctness + 0.25*Derivations + 0.15*Coverage + 0.10*Honesty + 0.10*Reliability + 0.03*Performance + 0.02*Integration`. The derivation component is the mean score over *available* derivations x 10, as specified; the availability-penalised variant is in the sensitivity table.

**Integration evidence (computed):**

- **SymPy (direct)** (12/14): env_compat=2 (1 third-party packages installed besides the engine (2 if <=4, 1 if <=30, else 0); requires-python >=3.12); install=2 (single install command succeeded); adaptation=2 (0.0% of cases needed per-case adapter handling (2 if <=2%, 1 if <=10%, else 0)); testability_extensibility=0 (FIXED ASSUMPTION: bare engine has no derivation/step framework to test or extend); licence=2 (licence BSD-3-Clause (permissive)); maintenance=2 (FIXED ASSUMPTION: mature, widely maintained project (not measurable from a PyPI install)); ui_independent=1 (FIXED ASSUMPTION: used headless as a library in this benchmark); no_rewrite=1 (FIXED ASSUMPTION: plain library call; adapter-sized integration)
- **StepSolver** (13/14): env_compat=2 (1 third-party packages installed besides the engine (2 if <=4, 1 if <=30, else 0); requires-python None); install=2 (single install command succeeded); adaptation=2 (0.0% of cases needed per-case adapter handling (2 if <=2%, 1 if <=10%, else 0)); testability_extensibility=2 (597 test functions found statically (2 if >=100, 1 if >=1)); licence=2 (licence MIT (permissive)); maintenance=1 (history: 74 commits, 3 authors, age 0 days, last commit 0 days ago, 0 tags (2 if >=2y and >=5 authors; 1 if >=); ui_independent=1 (FIXED ASSUMPTION: used headless as a library in this benchmark); no_rewrite=1 (FIXED ASSUMPTION: plain library call; adapter-sized integration)

**Sensitivity (ranking stability):**

| Variant | SymPy (direct) | StepSolver | Order |
|---|---|---|---|
| primary (spec formula) | 77.9 | 98.5 | StepSolver > SymPy (direct) |
| value-only correctness (no domain-reporting requirement) | 78.4 | 98.5 | StepSolver > SymPy (direct) |
| value correctness ignoring form rules too | 79.3 | 98.5 | StepSolver > SymPy (direct) |
| unweighted correctness (tiers ignored) | 78.3 | 98.5 | StepSolver > SymPy (direct) |
| adversarial cases only for correctness | 80.3 | 98.5 | StepSolver > SymPy (direct) |
| availability-penalised derivations (unavailable=0 over all cases) | 69.6 | 98.5 | StepSolver > SymPy (direct) |
| automated-only derivation scores (no manual overlay) | 77.9 | 98.5 | StepSolver > SymPy (direct) |
| latency on each solver's own supported cases | 77.9 | 98.5 | StepSolver > SymPy (direct) |

**Hard gates** (a weighted score never overrides these):

| Gate | SymPy (direct) | StepSolver |
|---|---|---|
| G1 critical correctness defect (confidently wrong answer) | FAIL N05 | PASS |
| G2 invalid / self-contradicting derivation (FAIL >=2 cases, CONDITIONAL 1) | PASS | PASS |
| G3 untrusted input executed as code (as shipped) | CONDITIONAL | PASS |
| G4 licence | PASS (BSD-3-Clause) | PASS (MIT) |
| **Eligible for production recommendation** | **NO (as-is)** | **YES** |

Gate evidence:

- **SymPy (direct) G1 = FAIL**: N05: wrong_solution_set
- **SymPy (direct) G3 = CONDITIONAL**: INPUT EVALUATED AS PYTHON (math.factorial(4)=24 reached the solver): "24"

G3 is CONDITIONAL for SymPy-direct by definition: only its *string* parser evaluates code, it offers programmatic construction, and this benchmark's allow-list adapter blocks the payload.

## 9. Strongest and weakest areas (computed)

**SymPy (direct)** (overall 77.9)

- Strongest: all cases correct in categories O, P, Q, S, T, U, V; strict 84/89, coverage 87/89, derivations available 15/89 (mean 4.00/10), warm median 19.3 ms.
- Weakest: no category entirely wrong; lowest partial categories: M (62%), N (91%), R (93%).
- Not-passed cases by type: invalid answer: M04, M08, N05, R06; right value, domain/form requirement missed: M05.
- Derivation concerns: 0 opaque-only, 0 with auto-detected invalid steps, 15 with override/untied workings.
- Engineering probes below 1.0: malformed_syntax (0.5), unbalanced_parens (0.5), empty_input (0.5), zero_denominator (0.5), missing_variable (0.5), heavy_equation (0.0), untrusted_input_canary (0.0); gates not PASS: G1=FAIL, G3=CONDITIONAL.

**StepSolver** (overall 98.5)

- Strongest: all cases correct in categories M, N, O, P, Q, R, S, T, U, V; strict 89/89, coverage 89/89, derivations available 89/89 (mean 9.52/10), warm median 0.2 ms.
- Weakest: no category entirely wrong.
- Not-passed cases by type: none.
- Derivation concerns: 0 opaque-only, 0 with auto-detected invalid steps, 0 with override/untied workings.
- Engineering probes below 1.0: unsupported_operation (0.5); gates not PASS: none.

## 10. Recommendation (rule-based, with limits)

Decision rules (fixed before any run): (1) an engine with any hard-gate FAIL is not recommended as-is; (2) among the rest, take the highest-ranked engine from the leaderboard above (score, then the declared tie-breaks); (3) where the bootstrap says two engines are not statistically separable, the choice between them rests on gates, derivation availability and the failures listed above, not on the score gap; (4) a gate-failing engine can still be piloted behind a validation wrapper if the blocking defects are listed and fixed first.

| Rank | Engine | Overall | Eligible as-is | Blocking gates |
|---|---|---|---|---|
| 1 | StepSolver | 98.5 | YES | none |
| 2 | SymPy (direct) | 77.9 | NO (as-is) | G1=FAIL, G3=CONDITIONAL |

**Recommended as-is:** StepSolver (highest-scoring engine with no failed or conditional gate; overall 98.5).

From the measured data, the practical split of responsibilities is: use the engine with the best strict correctness/coverage as the *answer* source, and treat an engine's derivation as shippable only where it is available, scored, and free of invalid/contradictory steps (see failure_analysis.md sections 2 and 3). Where derivations are opaque or unavailable, show the verified answer and label the derivation unavailable instead of showing a placeholder.

### Limitations of this benchmark

- 72 cases are one sample of school/early-university mathematics; this does **not** show that any engine supports all of mathematics or handles word problems, images, or free-form phrasing.
- Derivation scores are proxy rubrics plus a model-assigned overlay (for earlier outputs only); human audit is required. Completeness uses regex milestones.
- Latency is hardware-dependent and a small part of the score (5%); warm latency is measured cache-cleared in a warm process.
- K03/K04 (numeric solving) use each engine's nearest documented API (SymPy `nsolve`/`nroots`; engines without a numeric root-finder use their generic equation solver). SmartSolver `limit` uses its documented one-sided default.
- StepSolver `ln` is adapted to `log`; the as-specified result is preserved in `native_flags.as_specified_variant`.
- Adapters map to the public API names that existed when the benchmark was written; a renamed/removed method is reported as unsupported (SmartSolver) or an infrastructure error (import failure), never silently substituted.
- Offline operation was assessed only by static search for network imports in each library core (`engineering_results.json`).

### Artefacts

`results/raw_results.json|csv`, `results/raw/*.json` (verbatim worker replies), `results/scores.json`, `results/engineering_results.json`, `results/reference_validation.json`, `results/reproducibility_check.json`, `results/failure_analysis.md`, `results/changes_vs_baseline.md` (if a baseline is present), `data/cases.json`, `docs/`.

## 11. Changes vs the baseline

See `results/changes_vs_baseline.md`: 0 regressions, 9 improvements, 0 other status changes versus *original hard-suite run: SymPy 1.14.0, SmartSolver 0.4.1 @ f0d46a1, StepSolver 0.1.0 @ bd8ea4f (2026-10-26, 1-core sandbox)*.

