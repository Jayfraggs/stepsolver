# V2 generalisation stress-test analysis

The benchmark contains **72 core cases + 69 V2 stress cases = 141 total cases**. The core 72 retain the original IDs and expected answers; V2 cases are new adversarial variants designed to test whether the earlier fixes generalise. Unsupported cases count as coverage/correctness misses, not as evidence that a reference is wrong.

Reference validation: **PASS (69/69 V2 references)**.

## Stress-suite headline by solver

| Solver | Strictly correct | Covered | Invalid answers | Unsupported / declined | Runtime errors / timeouts | Mean derivation / 10 |
|---|---:|---:|---:|---:|---:|---:|
| sympy-direct | 62/69 (89.9%) | 68/69 (98.6%) | 2 | 0 | 0 | 4.43 |
| smartsolver | n/a | n/a | n/a | n/a | n/a | n/a |
| stepsolver | 69/69 (100.0%) | 69/69 (100.0%) | 0 | 0 | 0 | 9.39 |

## Strict-correct results by category

| Category | Cases | sympy-direct | smartsolver | stepsolver |
|---|---:|---:|---:|---:|
| A | 5 | 5/5 | 0/5 | 5/5 |
| B | 5 | 3/5 | 0/5 | 5/5 |
| C | 6 | 6/6 | 0/6 | 6/6 |
| D | 5 | 5/5 | 0/5 | 5/5 |
| E | 5 | 5/5 | 0/5 | 5/5 |
| F | 6 | 6/6 | 0/6 | 6/6 |
| G | 7 | 6/7 | 0/7 | 7/7 |
| H | 5 | 5/5 | 0/5 | 5/5 |
| I | 5 | 5/5 | 0/5 | 5/5 |
| J | 4 | 4/4 | 0/4 | 4/4 |
| K | 8 | 7/8 | 0/8 | 8/8 |
| L | 8 | 5/8 | 0/8 | 8/8 |

## Numerical API dispatch audit

Cases with an explicit initial guess must be sent through StepSolver's native `nsolve(...)` API; K04 intentionally has no guess and remains the generic high-degree polynomial fallback probe. This prevents the adapter from silently scoring `solve(...)` as if the new numeric API had been tested.

| Case | Initial guess | Expected dispatch | Observed input / call | Dispatch check | Outcome |
|---|---|---|---|---|---|
| K03 | 0.7 | native nsolve API | nsolve(cos(x) = x, x, 0.7) | PASS | valid |
| K04 | none | generic polynomial fallback | solve(x^5 - x - 1 = 0, x) | PASS | valid |
| K08 | 2 | native nsolve API | nsolve(x^3 - 2*x - 5 = 0, x, 2) | PASS | valid |
| K09 | 0.5 | native nsolve API | nsolve(exp(-x) = x, x, 0.5) | PASS | valid |
| K10 | 0.5 | native nsolve API | nsolve(sin(x) = 1/2, x, 0.5) | PASS | valid |
| K11 | 2.5 | native nsolve API | nsolve(ln(x) = 1, x, 2.5) | PASS | valid |

A `PASS` in this table confirms only correct adapter dispatch, not that the numerical result is correct; correctness and derivation scores are reported separately above.

## StepSolver misses in the V2 stress set

No strict-correctness misses in the V2 stress set.

## StepSolver opacity and latency by operation

| Operation | V2 cases | First-call median (ms) | Max (ms) |
|---|---:|---:|---:|
| det | 1 | 0.00 | 0.00 |
| diff | 4 | 20.78 | 59.08 |
| dsolve | 2 | 360.71 | 445.12 |
| evaluate | 7 | 0.00 | 4.02 |
| expand | 1 | 3.03 | 3.03 |
| factor | 2 | 4.94 | 6.05 |
| gradient | 2 | 15.09 | 19.89 |
| integrate | 7 | 22.21 | 97.44 |
| inverse | 1 | 0.00 | 0.00 |
| limit | 5 | 28.00 | 86.21 |
| nsolve | 4 | 7.34 | 11.07 |
| partial_derivative | 2 | 10.86 | 16.00 |
| partial_fractions | 1 | 14.45 | 14.45 |
| rref | 2 | 1.65 | 3.29 |
| simplify | 7 | 6.85 | 97.50 |
| solve | 15 | 52.25 | 150.64 |
| solve_inequality | 3 | 135.77 | 136.41 |
| solve_system | 3 | 16.00 | 17.70 |

Opaque placeholder-step cases: **0 / 69**.

## Direct StepSolver parser/printer probes

- Printer probes: 5 pass, 0 fail, 0 inconclusive.
- Native `ln` alias: pass.
- Unknown function probes failing safely: 0 / 3.
- Zero-denominator probe: pass.

Detailed direct probe evidence is in `stepsolver_v2_diagnostics.json`. Inconclusive printer probes are not passes and should be manually inspected against the step strings.

## How to interpret

The stress set is intended to expose overfitting, unsupported mathematical families, invalid domain transformations, and regressions. A decline is a coverage miss; an answer can be covered but wrong. The fixed answer judge checks the declared mathematical result, while direct printer probes inspect rendered intermediate expressions. Latencies are runtime-specific; compare them only across engines run in the same Colab session. Reference-validation failures must be corrected before trusting solver scores.
