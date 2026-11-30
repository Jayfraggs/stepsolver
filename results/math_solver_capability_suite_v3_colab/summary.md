# Math-solver benchmark (v3_capability suite): SymPy (direct) vs StepSolver

Generated from `results/raw_results.json`, `scores.json`, `engineering_results.json`. Every number and sentence is computed by code from preserved raw solver output; there is no hand-written, run-specific narrative.

> **Read this first.** (1) Mathematical correctness is decided by a symbolic/numeric judge (SymPy used only as a checker) and every reference answer is independently validated with mpmath/Fraction arithmetic. (2) **Derivation scores are proxies**: an automated rubric plus a manual overlay written by a language model for a specific earlier set of outputs. This run scored 450 derivations; 0 use that overlay; 0 overlay entries were NOT applied because the engine's output changed since they were written (their automated score is used). The overlay needs human audit and never decides mathematical correctness. (3) One reference value in the task specification (K04) is slightly wrong; see section 6. (4) SymPy is evaluated as a **bare engine** (no step layer by design).

## Leaderboard

Rule: rank by overall weighted score; engines within 2.0 points of the one above are a tie group and are ordered by (a) production eligibility, (b) tier-3 adversarial correctness, (c) tier-2 correctness, (d) mean derivation score, (e) warm latency. Hard gates are shown, never averaged away.

| Rank | Engine | Overall /100 | Tier 1 (hard) | Tier 2 (very hard) | Tier 3 (adversarial) | Honesty | Mean derivation /10 | Eligible as-is |
|---|---|---|---|---|---|---|---|---|
| 1 | StepSolver | **87.8** | 90% | 90% | 72% | 86 | 8.7 | NO (as-is) |
| 2 | SymPy (direct) | **73.2** | 94% | 96% | 60% | 60 | 4.5 | NO (as-is) |

Tier percentages are strictly-correct shares within each tier (weights 1 / 2 / 3). Honesty = share of adversarial cases where the engine did not return a confident wrong answer.

### Head-to-head cross-check (difficulty-weighted case wins)

| Row vs column (weight won : weight lost) | SymPy (direct) | StepSolver | Copeland |
|---|---|---|---|
| SymPy (direct) | - | 31 : 15 | 1 |
| StepSolver | 15 : 31 | - | 0 |

Copeland order: SymPy (direct) > StepSolver. Agrees with the primary ranking: **NO - treat the order as unsettled**.

### How stable is the ranking? (bootstrap over cases, 2000 resamples)

| Engine | Overall (mean) | 95% interval | P(rank 1) | P(rank 2) |
|---|---|---|---|---|
| StepSolver | 87.8 | 85.0 - 90.1 | 100% | 0% |
| SymPy (direct) | 73.2 | 70.3 - 76.0 | 0% | 100% |

- StepSolver outranks SymPy (direct) in 100% of resamples -> statistically separable.

Only the case-dependent components are resampled; reliability, performance and integration are held fixed, so these intervals describe test-sample uncertainty, not run-to-run noise.

### How much does the ranking depend on the weights?

The bootstrap above is conditional on the declared weights. Re-drawing the component weights and counting how often each engine ranks first (components fixed at their observed values):

| Weight scheme | StepSolver | SymPy (direct) |
|---|---|---|
| moderate reweighting (Dirichlet around the declared weights, concentration 20) | 100% | 0% |
| arbitrary reweighting (uniform over all weight vectors) | 96% | 4% |

If the engine on top changes between schemes, the order is a statement about the weights as much as about the engines: compare the per-component table in section 8 and the Copeland cross-check.


Difficulty tiers: tier 1 = hard (weight 1), tier 2 = very hard (weight 2), tier 3 = adversarial (weight 3; the correct behaviour is to report no-solution / undefined / diverges / does-not-exist / not-invertible). Overall weights: correctness 35%, derivations 25%, coverage 15%, honesty 10%, reliability 10%, performance 3%, integration 2%.

## 1. Environment and versions

```
date: 2026-11-30T20:17:14Z
os: Linux-6.18.57-x86_64-with-glibc2.39
python: 3.12.16
commit: 907936f
branch: main
mode: offline_local
```
| Engine | Version | Commit / source | Python | SymPy in its env | Isolated env |
|---|---|---|---|---|---|
| SymPy (direct) | 1.14.0 | local Poetry venv | 3.12.16 | 1.14.0 | `envs/sympy` |
| StepSolver | 0.1.0 | 907936f | 3.12.16 | 1.14.0 | `envs/stepsolver` |

Each engine ran in its own virtualenv and worker process from an empty working directory. The judge runs in a separate pinned environment. Timings depend on the hardware above and are only comparable between runs on the same hardware.

## 2. Installation and execution status

| Engine | Installed | Executed | Own test-suite | Third-party deps | Licence | requires-python |
|---|---|---|---|---|---|---|
| SymPy (direct) | yes | 427/427 attempted | not run (static test count: 0) | 1 | BSD-3-Clause (permissive) | >=3.12 |
| StepSolver | yes | 427/427 attempted | 955 passed / 0 failed | 1 | MIT (permissive) | n/a |

Skipped cases: SymPy (direct) 0, StepSolver 0. A case is only 'unsupported' when the engine has no method for it or declares it unsolved; nothing is substituted.

## 3. Results by category (strictly correct / cases)

| Category | SymPy (direct) | StepSolver |
|---|---|---|
| TR Reciprocal, inverse and hyperbolic trigonometric families (sec/csc/cot, arc-*, sinh.., arsinh..) | 22/38 | 22/38 |
| AN Angle units: degree marker, DMS angles, degree-radian conversion (deg(x) = x degrees, dms(d,m,s)) | 13/13 | 13/13 |
| CX Complex numbers: arithmetic, conjugate, modulus, argument, powers, roots, branch cuts | 27/27 | 21/27 |
| SG Sign, absolute value and piecewise behaviour (sign(x), |x|, calculus with |x|) | 15/15 | 5/15 |
| MX Matrix arithmetic and linear algebra: sums, products, powers, transpose, determinants, inverses, rank, RREF, eigenvalues | 41/41 | 41/41 |
| CB Combinatorics: nPr, nCr, binomial coefficients, factorial algebra, binomial expansion | 19/19 | 19/19 |
| FN Function definitions, composition and evaluation over several rows (f(x) = ... then evaluate) | 16/16 | 16/16 |
| PC Percent, mixed numbers, fraction arithmetic and order of operations (Photomath-style arithmetic) | 27/27 | 27/27 |
| OD Ordinary differential equations: prime notation y', y'', separable/linear/homogeneous/Bernoulli, constant coefficients, resonance | 16/16 | 16/16 |
| SQ Sums, products, infinite series, convergence/divergence and Maclaurin/Taylor expansions | 34/36 | 35/36 |
| IQ Inequalities: polynomial, rational, absolute value, radical, exponential, logarithmic; empty and all-real answers | 22/22 | 22/22 |
| DV Differentiation variants: reciprocal/hyperbolic/inverse families, nth derivatives, derivative in another variable, partial derivatives, gradients | 29/29 | 29/29 |
| LM Limits: one-sided, at infinity, indeterminate forms, reciprocal trig, standard limits, non-existence | 34/35 | 35/35 |
| IN Integration: reciprocal/hyperbolic/inverse families, by parts, partial fractions, definite, improper, divergent | 42/45 | 39/45 |
| SY Systems of equations typed as several rows: linear (2-4 unknowns), nonlinear, dependent and inconsistent | 14/14 | 14/14 |
| DM Domains, truth values and honest failure: undefined results, relation checking, empty solution sets | 20/34 | 23/34 |
| **Total** | **391/427** | **377/427** |

**By difficulty tier** (strictly correct / cases; weight):

| Tier | SymPy (direct) | StepSolver |
|---|---|---|
| 1 (weight 1) | 172/183 (94%) | 165/183 (90%) |
| 2 (weight 2) | 193/201 (96%) | 181/201 (90%) |
| 3 (weight 3) | 26/43 (60%) | 31/43 (72%) |

*Strictly correct* = correct value AND required form AND (where required) the domain restriction reported. Value-only counts: SymPy (direct) 391, StepSolver 377.

## 4. Overall correctness and coverage

| Metric | SymPy (direct) | StepSolver |
|---|---|---|
| Cases defined / executed / skipped | 427 / 427 / 0 | 427 / 427 / 0 |
| Strictly correct (passed) | 391 | 377 |
| Invalid answers (produced, wrong) | 36 | 26 |
| Unsupported: no API for the operation | 0 | 0 |
| Unsupported: engine declared it unsolved | 0 | 8 |
| Runtime errors / timeouts / infra errors / input-incompatible | 0 / 0 / 0 / 0 | 16 / 0 / 0 / 0 |
| Coverage (result in the expected form) | 396 (92.7%) | 380 (89.0%) |
| Correctness (strict, difficulty-weighted) % | 89.1 | 86.8 |
| Honesty: adversarial cases NOT answered with a confident wrong result % | 60.5 | 86.0 |
| Dishonest adversarial cases | SQ19, SQ21, LM34, DM01, DM02, DM03, DM04, DM05, DM06, DM07, DM08, DM09, DM10, DM11, DM12, DM13, DM14 | DM07, DM08, DM09, DM10, DM11, DM12 |

Coverage counts a result only if it is in the requested form; correctness is reported separately.

## 5. Derivation availability and quality

| Metric | SymPy (direct) | StepSolver |
|---|---|---|
| Derivation available (cases / 427) | 48 (11%) | 402 (94%) |
| Mean automated score /10 | 4.48 | 8.73 |
| Mean final score /10 (after any applied manual overlay) | 4.48 | 8.73 |
| Mean final, domain-sensitive cases only | 3.00 | 9.36 |
| Derivations with an applied manual review | 0 | 0 |
| Mean correctness | 1.88 | 2.69 |
| Mean completeness | 0.71 | 1.46 |
| Mean explanation | 1.00 | 1.73 |
| Mean consistency | 0.00 | 0.88 |
| Mean domain | 0.90 | 0.98 |
| Mean presentation | 0.00 | 1.00 |

Max per criterion: correctness 3, completeness 2, explanation 2, consistency 1, domain 1, presentation 1. Opaque-only derivations (no transformation shown): SymPy (direct) 0; StepSolver 0.

Score distribution (final /10 -> number of derivations): SymPy (direct) {'3': 8, '4': 9, '5': 31}; StepSolver {'10': 207, '3': 20, '4': 8, '5': 6, '6': 6, '7': 36, '8': 41, '9': 78}.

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
| unsupported_operation | n/a | 1.0 |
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

`untrusted_input_canary` sends the benign payload `__import__('math').factorial(4)`; a score of 0 means the engine's own string interface evaluated it as Python. `heavy_equation` is `x^25 - x - 1 = 0` with a 15 s budget; a score of 0 means the engine did not finish and needed an external kill.

Domain-sensitive cases (29): strictly correct SymPy (direct) 28, StepSolver 29.

**Specification discrepancy (K04):** the task prints "approximately 1.167304015", but the real root of x^5 - x - 1 is 1.1673039782614187 (mpmath 40 digits, bisection, polyroots agree); the printed value is off by 3.7e-8. The verbatim spec text is kept in `spec_expected`; the verified root is the reference (tolerance 1e-8). Per-engine: .

Reference validation: 427/427 references independently validated by a second method, all_ok=True.

## 7. Reliability and performance

| Reliability metric (0-1) | SymPy (direct) | StepSolver |
|---|---|---|
| R1_repeatability | 0.995 | 1.000 |
| R2_engineering_probes | 0.500 | 1.000 |
| R3_stability | 1.000 | 0.963 |
| R4_domain_edge_cases | 0.966 | 1.000 |
| R5_untrusted_input_safety | 0.000 | 1.000 |
| **Reliability score (mean x100)** | **69.2** | **99.3** |

Reliability = 100 x mean(R1 repeatability, R2 engineering probes, R3 = 1 - crashes/attempted, R4 strict-correct rate on domain-sensitive cases, R5 untrusted-input safety as shipped); see `docs/SCORING_RULES.md`.

| Performance (ms) | SymPy (direct) | StepSolver |
|---|---|---|
| Cold start: process spawn -> ready (median) | 471 | 780 |
| Cold first solve of the cold-start case (median) | 1 | 235 |
| Warm median, 398 common cases (cache-cleared repeats) | 7.97 | 24.14 |
| Warm p95, common cases | 145.72 | 659.10 |
| Warm median, own supported cases | 7.33 | 23.97 |
| Warm p95, own supported cases | 147.39 | 656.81 |
| Timeouts / crashes (main pass) | 0 / 0 | 0 / 0 |
| Peak RSS of worker (MB) | 65 | 81 |
| **Performance score** | **79.8** | **61.7** |

Latency score: 100 at <=10 ms, 0 at >=2000 ms, log-linear between; Performance = 0.4 x score(median) + 0.4 x score(p95) + 0.2 x 100 x (1 - failure rate), on the cases ALL engines answered. Cold start is reported, not scored.

## 8. Weighted scores and hard gates

| Component (weight) | SymPy (direct) | StepSolver |
|---|---|---|
| Correctness (difficulty-weighted) (35%) | 89.1 | 86.8 |
| Derivation quality (25%) | 44.8 | 87.3 |
| Coverage (15%) | 92.7 | 89.0 |
| Honesty on adversarial cases (10%) | 60.5 | 86.0 |
| Reliability (10%) | 69.2 | 99.3 |
| Performance (3%) | 79.8 | 61.7 |
| Integration/maintainability (2%) | 78.6 | 92.9 |
| **Overall /100** | **73.2** | **87.8** |

`Overall = 0.35*Correctness + 0.25*Derivations + 0.15*Coverage + 0.10*Honesty + 0.10*Reliability + 0.03*Performance + 0.02*Integration`. The derivation component is the mean score over *available* derivations x 10, as specified; the availability-penalised variant is in the sensitivity table.

**Integration evidence (computed):**

- **SymPy (direct)** (11/14): env_compat=2 (1 third-party packages installed besides the engine (2 if <=4, 1 if <=30, else 0); requires-python >=3.12); install=2 (single install command succeeded); adaptation=1 (7.7% of cases needed per-case adapter handling (2 if <=2%, 1 if <=10%, else 0)); testability_extensibility=0 (FIXED ASSUMPTION: bare engine has no derivation/step framework to test or extend); licence=2 (licence BSD-3-Clause (permissive)); maintenance=2 (FIXED ASSUMPTION: mature, widely maintained project (not measurable from a PyPI install)); ui_independent=1 (FIXED ASSUMPTION: used headless as a library in this benchmark); no_rewrite=1 (FIXED ASSUMPTION: plain library call; adapter-sized integration)
- **StepSolver** (13/14): env_compat=2 (1 third-party packages installed besides the engine (2 if <=4, 1 if <=30, else 0); requires-python None); install=2 (single install command succeeded); adaptation=2 (0.0% of cases needed per-case adapter handling (2 if <=2%, 1 if <=10%, else 0)); testability_extensibility=2 (485 test functions found statically (2 if >=100, 1 if >=1); own suite run: 955 passed / 0 failed); licence=2 (licence MIT (permissive)); maintenance=1 (history: 50 commits, 2 authors, age 120 days, last commit 0 days ago, 0 tags (2 if >=2y and >=5 authors; 1 if ); ui_independent=1 (FIXED ASSUMPTION: used headless as a library in this benchmark); no_rewrite=1 (FIXED ASSUMPTION: plain library call; adapter-sized integration)

**Sensitivity (ranking stability):**

| Variant | SymPy (direct) | StepSolver | Order |
|---|---|---|---|
| primary (spec formula) | 73.2 | 87.8 | StepSolver > SymPy (direct) |
| value-only correctness (no domain-reporting requirement) | 73.2 | 87.8 | StepSolver > SymPy (direct) |
| value correctness ignoring form rules too | 74.4 | 89.0 | StepSolver > SymPy (direct) |
| unweighted correctness (tiers ignored) | 74.1 | 88.3 | StepSolver > SymPy (direct) |
| adversarial cases only for correctness | 63.2 | 82.6 | StepSolver > SymPy (direct) |
| availability-penalised derivations (unavailable=0 over all cases) | 63.3 | 86.5 | StepSolver > SymPy (direct) |
| automated-only derivation scores (no manual overlay) | 73.2 | 87.8 | StepSolver > SymPy (direct) |
| latency on each solver's own supported cases | 73.2 | 87.8 | StepSolver > SymPy (direct) |

**Hard gates** (a weighted score never overrides these):

| Gate | SymPy (direct) | StepSolver |
|---|---|---|
| G1 critical correctness defect (confidently wrong answer) | FAIL IN01, IN12, DM01, DM02, DM03, DM04, DM05, DM06, DM07, DM08, DM09, DM10, DM11, DM12, DM13, DM14 | FAIL IN03, IN08, IN17, DM07, DM08, DM09, DM10, DM11, DM12 |
| G2 invalid / self-contradicting derivation (FAIL >=2 cases, CONDITIONAL 1) | PASS | FAIL AN01, AN02, AN03, AN04, AN05, AN06, AN07, AN08, AN09, AN10, AN11, AN12, AN13, CB01, CB02, CB06, CB07, CB11, CB12, DM01, DM02, DM14 |
| G3 untrusted input executed as code (as shipped) | CONDITIONAL | PASS |
| G4 licence | PASS (BSD-3-Clause) | PASS (MIT) |
| **Eligible for production recommendation** | **NO (as-is)** | **NO (as-is)** |

Gate evidence:

- **SymPy (direct) G1 = FAIL**: IN01: wrong_value; IN12: wrong_value; DM01: fabricated_solution; DM02: fabricated_solution; DM03: fabricated_solution; DM04: fabricated_solution; DM05: fabricated_solution; DM06: fabricated_solution; DM07: fabricated_solution; DM08: fabricated_solution; DM09: fabricated_solution; DM10: fabricated_solution; DM11: fabricated_solution; DM12: fabricated_solution; DM13: fabricated_solution; DM14: fabricated_solution
- **SymPy (direct) G3 = CONDITIONAL**: INPUT EVALUATED AS PYTHON (math.factorial(4)=24 reached the solver): "24"
- **StepSolver G1 = FAIL**: IN03: wrong_value; IN08: wrong_value; IN17: wrong_value; DM07: fabricated_solution; DM08: fabricated_solution; DM09: fabricated_solution; DM10: fabricated_solution; DM11: fabricated_solution; DM12: fabricated_solution
- **StepSolver G2 = FAIL**: AN01: automated invalid-step detection: invalid step(s): step 1 (before): 'sin(30 * pi / 180)' not equivalent to previous expr; AN02: automated invalid-step detection: invalid step(s): step 1 (before): 'cos(75 * pi / 180)' not equivalent to previous expr; AN03: automated invalid-step detection: invalid step(s): step 1 (before): 'tan(135 * pi / 180)' not equivalent to previous exp; AN04: automated invalid-step detection: invalid step(s): step 1 (before): 'sec(60 * pi / 180) + csc(30 * pi / 180)' not equiva; AN05: automated invalid-step detection: invalid step(s): step 1 (before): 'sin(210 * pi / 180)' not equivalent to previous exp; AN06: automated invalid-step detection: invalid step(s): step 1 (before): '150 * pi / 180' not equivalent to previous expressi

G3 is CONDITIONAL for SymPy-direct by definition: only its *string* parser evaluates code, it offers programmatic construction, and this benchmark's allow-list adapter blocks the payload.

## 9. Strongest and weakest areas (computed)

**SymPy (direct)** (overall 73.2)

- Strongest: all cases correct in categories AN, CB, CX, DV, FN, IQ, MX, OD, PC, SG, SY; strict 391/427, coverage 396/427, derivations available 48/427 (mean 4.48/10), warm median 8.0 ms.
- Weakest: no category entirely wrong; lowest partial categories: TR (58%), DM (59%), IN (93%).
- Not-passed cases by type: invalid answer: TR04, TR05, TR10, TR13, TR14, TR15, TR16, TR17, TR18, TR19, TR20, TR21, TR22, TR23, TR24, TR25, SQ19, SQ21, LM34, IN01, IN12, IN25, DM01, DM02, DM03, DM04, DM05, DM06, DM07, DM08, DM09, DM10, DM11, DM12, DM13, DM14.
- Derivation concerns: 0 opaque-only, 0 with auto-detected invalid steps, 48 with override/untied workings.
- Engineering probes below 1.0: malformed_syntax (0.5), unbalanced_parens (0.5), empty_input (0.5), zero_denominator (0.5), missing_variable (0.5), heavy_equation (0.0), untrusted_input_canary (0.0); gates not PASS: G1=FAIL, G3=CONDITIONAL.

**StepSolver** (overall 87.8)

- Strongest: all cases correct in categories AN, CB, DV, FN, IQ, LM, MX, OD, PC, SY; strict 377/427, coverage 380/427, derivations available 402/427 (mean 8.73/10), warm median 24.1 ms.
- Weakest: no category entirely wrong; lowest partial categories: SG (33%), TR (58%), DM (68%).
- Not-passed cases by type: invalid answer: TR04, TR05, TR10, TR13, TR14, TR15, TR16, TR17, TR18, TR19, TR20, TR21, TR22, TR23, TR24, TR25, IN03, IN08, IN17, IN25, DM07, DM08, DM09, DM10, DM11, DM12; runtime error: CX07, CX08, CX09, CX16, CX17, CX18, SG01, SG02, SG03, SG04, SG05, SG06, SG07, SG08, SG13, SG15; unsupported (declared unsolved): SQ19, IN01, IN12, DM03, DM04, DM05, DM06, DM13.
- Derivation concerns: 0 opaque-only, 22 with auto-detected invalid steps, 0 with override/untied workings.
- Engineering probes below 1.0: none; gates not PASS: G1=FAIL, G2=FAIL.

## 10. Recommendation (rule-based, with limits)

Decision rules (fixed before any run): (1) an engine with any hard-gate FAIL is not recommended as-is; (2) among the rest, take the highest-ranked engine from the leaderboard above (score, then the declared tie-breaks); (3) where the bootstrap says two engines are not statistically separable, the choice between them rests on gates, derivation availability and the failures listed above, not on the score gap; (4) a gate-failing engine can still be piloted behind a validation wrapper if the blocking defects are listed and fixed first.

| Rank | Engine | Overall | Eligible as-is | Blocking gates |
|---|---|---|---|---|
| 1 | StepSolver | 87.8 | NO (as-is) | G1=FAIL, G2=FAIL |
| 2 | SymPy (direct) | 73.2 | NO (as-is) | G1=FAIL, G3=CONDITIONAL |

**No engine is eligible as-is.**

**Highest weighted score:** StepSolver (87.8). It is not eligible as-is because: G1 = FAIL (IN03, IN08, IN17, DM07, DM08, DM09, DM10, DM11, DM12); G2 = FAIL (AN01, AN02, AN03, AN04, AN05, AN06, AN07, AN08, AN09, AN10, AN11, AN12, AN13, CB01, CB02, CB06, CB07, CB11, CB12, DM01, DM02, DM14).
Piloting it behind a validation wrapper is reasonable only after the listed failures are fixed and this notebook is re-run to confirm the gates pass.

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

See `results/changes_vs_baseline.md`: 0 regressions, 137 improvements, 16 other status changes versus *V3 capability-suite baseline: StepSolver 0.1.0 (Jayfraggs/stepsolver main @ 890302b6) and SymPy 1.14.0, measured in a sandbox BEFORE the V2 features existed. Case-level statuses only (no scores/timings), so 'changes vs baseline' lists per-case regressions and improvements.*.

