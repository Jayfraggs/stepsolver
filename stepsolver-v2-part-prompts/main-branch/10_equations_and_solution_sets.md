# Part 10 — Equations, systems and the solution-set model

**Goal:** complete equation families with correct solution-set types, domains and multiple methods.
**Depends on:** 07, 08, 09.

## Solution-set model
`SolutionSet` variants: finite set, interval union, empty, `all_in_domain` (identity) with exclusions,
parametric/case split, complex set, compound (and/or). Always carries the domain and excluded points.
Fixes the reported identity/contradiction/domain failures: classify as identity (all values in the allowed
domain), conditional, or contradiction, **with exclusions**, never a bare "all real numbers".

## Families
Linear; quadratic (factoring, completing the square, quadratic formula as separate methods; Part 08);
polynomial (factoring, rational roots, biquadratic substitution, numeric fallback labelled approximate);
rational (multiply by LCD, exclude denominator roots, verify); radical (isolate -> power -> **check extraneous
roots**); exponential (common base, logarithm, change of base); logarithmic (combine, convert, domain check);
absolute value (case split, verify each case); trigonometric equations are in Part 12; parameterised equations
with case splits (`a=0`, `a!=0`, discriminant cases); compound equations ("and"/"or").
**Systems:** 2x2 and 3x3 linear (substitution, elimination, matrix/Cramer once Part 16 exists), nonlinear
2x2, inconsistent / dependent (parametric solution) / unique, with the type stated.

## Rules
- Real/complex per `options.domain`; show the secondary complex solutions only as labelled extras.
- Every candidate root is substituted into the **original** equation; extraneous roots are shown being rejected.
- Numeric solving states method, initial guess/bracket, tolerance, iterations, residuals.

## Tests
- Corpus of at least 15 cases per family including degenerate, no-solution, identity and domain-excluded cases.
- Property: every returned root satisfies the original equation exactly or within stated tolerance.
- Method-agreement tests for quadratics and systems.
- Named regressions for the reported identity, domain and extraneous-root classes.

## Acceptance
Capability matrix equations/systems rows demonstrated; solution-set types documented in `docs/solution-sets.md`.
