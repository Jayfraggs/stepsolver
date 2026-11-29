# Prompt 07 — Never Discard Valid Results; Inequality and Integral Coverage

You are continuing the StepSolver fork at benchmark revision `25b6f49c` (or the current checked-out branch). Implement the fixes in this prompt, including tests. Do not stop at recommendations or a design document.

## Mission

Prevent StepSolver from discarding mathematically valid backend results just because a preferred worked-step template is unavailable. Expand the relevant inequality and integration handlers with truthful, verifiable working. Inspect the current outcome types, handler dispatch, derivation rules, result verifier, and worker serialization before making changes.

## A. Preserve verified symbolic answers — cases O05, O06, O08, R07, R09, R13, R14, R15

The symbolic backend reportedly computes a result or antiderivative, but the operation is converted to `UnsolvedResult` if StepSolver cannot create a specific step template.

- Separate **result computation/verification** from **derivation-template availability**. A missing step template must not erase an otherwise valid answer.
- If a backend result is valid and can be verified, return a structured exact result with honest working, even if the derivation is temporarily less detailed than ideal.
- Do not present a fabricated derivation or claim a rule was applied when it was not. If the system has a generic exact-result fallback, use the existing structured mechanism and label its limitation honestly.
- Continue returning `UnsolvedResult` only when the operation genuinely cannot be solved, the backend has no valid result, or verification fails under the operation's correctness contract.
- Add tests ensuring backend results survive missing-template cases, and tests proving invalid/unverified answers are still rejected.

## B. Rational, polynomial, and absolute-value inequalities — O05, O06, O08

Generalize the sign-chart workflow rather than writing case-specific branches.

- Support rational inequalities `P(x)/Q(x) >, >=, <, <= 0`, including higher-degree numerator/denominator polynomials and repeated roots.
- Find critical points from real zeros of `P` and real poles/zeros of `Q`; sort and de-duplicate them correctly.
- Determine interval signs using mathematically sound interval testing or multiplicity-aware reasoning. Include endpoint inclusion/exclusion correctly for strict versus non-strict inequalities.
- Never include denominator zeros in the solution set, even when a factor cancels algebraically.
- Extend absolute-value inequalities by reducing them to equivalent branches/intervals where valid; cover forms such as `|P(x)| < a`, `|P(x)| >= a`, and expressions with a nonnegative right-hand side. Handle domain requirements explicitly.
- Emit a sign-chart derivation with critical points, interval signs, and the final set/interval union.
- Add generalized tests for linear/quadratic/cubic numerators, rational expressions, repeated roots, inequalities with no solutions/all valid points, endpoint behavior, and absolute-value inequalities.

## C. Structured integration steps — R07, R09, R13, R14, R15

Add worked-step templates for missing integration families without sacrificing answer correctness.

- **Integration by parts:** use `∫u dv = uv − ∫v du`; show the chosen `u` and `dv`, compute `du` and `v`, substitute, and finish the remaining integral.
- **Inverse-trigonometric standard forms/substitutions:** recognize applicable forms, show the substitution or standard identity, respect domain assumptions, and verify the candidate derivative.
- **Improper and infinite-limit integrals:** convert to limits where appropriate; evaluate endpoint/singularity limits explicitly; distinguish convergence from divergence. Do not treat a symbolic finite-looking expression as convergent without the required limit checks.
- Where supported by the installed SymPy version, use `sympy.integrals.manualintegrate.integral_steps` as a structured hint tree, then translate relevant nodes into StepSolver's own human-readable derivation schema. Treat the hint tree as guidance, not as a trusted final answer.
- Verify antiderivatives by differentiating `F` and checking against the integrand; verify definite integrals with correct bounds and convergence semantics.
- If a dedicated template is unavailable but a verified answer exists, follow Section A rather than discarding it.

## Cross-cutting constraints

- Keep derivations mathematically honest. A generic final-result step is preferable to invented steps, but it must not hide an incorrect result.
- Preserve original-domain restrictions using the project's established constraint metadata.
- Do not introduce benchmark-case-ID conditionals in production code.
- Avoid redundant calls to expensive symbolic APIs while implementing these rules; Prompt 10 handles broader performance work.

## Acceptance gate

- O05, O06, O08 no longer decline valid supported inequality results because a specific step template is missing.
- R07, R09, R13, R14, R15 return verified answers when the backend can solve them, with substantive steps for the new templates where applicable.
- Added tests cover rational and absolute-value sign charts, integration by parts, inverse-trig forms, and improper integrals including divergent examples.
- Existing inequality/integration behavior does not regress. Report test commands, outcomes, and any unsupported edge cases honestly.
