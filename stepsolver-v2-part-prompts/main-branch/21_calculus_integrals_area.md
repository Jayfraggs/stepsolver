# Part 21 — Calculus II: integrals and area

**Goal:** indefinite/definite/improper integrals with human methods, plus area data.
**Depends on:** 20, 09, 15.

## Indefinite
Power, sums, constants, exp, trig, `1/x`, inverse-trig forms; **u-substitution** (deterministic candidate search);
**integration by parts** (LIATE, repeated, cyclic, tabular); trig integrals (powers of sin/cos, sec/tan); trig
substitution; completing the square; partial fractions (reuse Part 09); rational and radical integrals. `+ C` stated.

## Definite and improper
Fundamental theorem steps; substitution with changed bounds; even/odd symmetry shortcut; improper integrals
(infinite bounds and interior/endpoint discontinuities) with limit-based convergence/divergence classification.

## Applications
Area under a curve; area between curves (find intersections via Parts 13/14, split at crossings, integrate
`|f-g|`); average value; stretch: arc length, volumes of revolution. Output shading data for Part 15.

## Verification and honesty
Differentiate the antiderivative and compare symbolically + numerically; definite results checked with mpmath
quadrature. Non-elementary integrals (e.g. `e^{-x^2}`) are labelled `unsupported` or returned as a clearly named
special function with `answer_only`/`partial` completeness. **Never fabricate steps for a backend-only answer.**

## Tests
Seeded families per technique; technique-selection tests (the named method matches); reported failure
regressions; improper-integral classification table; area-between-curves with multiple crossings.

## Acceptance
Capability matrix integrals rows demonstrated or `partial`; technique-selection order documented.
