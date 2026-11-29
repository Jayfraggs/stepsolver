# Part 20 — Calculus I: derivatives, limits, tangents

**Goal:** robust differentiation and limits with classroom derivations (build before Part 19).
**Depends on:** 13.

## Derivatives
Power, constant multiple, sum, product, quotient, chain; trig/inverse trig/hyperbolic, exponential/log (any
base); implicit differentiation; logarithmic differentiation; higher-order; derivative from the **limit
definition** as a selectable method; tangent and normal lines (link Part 13 `analysis_ref`); critical points.
One rule per step, rule named, intermediate derivatives of sub-expressions shown.

## Limits
Direct substitution; factor-and-cancel; rationalise/conjugate; special limits (`sin x/x`, `(1+1/n)^n`, `(e^x-1)/x`);
**L'Hôpital's rule** for all indeterminate forms (0/0, ∞/∞, 0·∞, ∞−∞, 1^∞, 0^0, ∞^0 via logarithms), stating why it
applies each time; limits at infinity (dominant terms); one-sided limits; infinite limits; squeeze theorem templates;
continuity check at a point. Honest outcomes: `exact`, `divergent`, `undefined` (limit does not exist, with the
one-sided values), `unsupported`.

## Verification
Derivatives: symbolic comparison plus numerical difference quotients at several points. Limits: high-precision
numeric approach from both sides with Richardson extrapolation as a sanity check (labelled as a check, not proof).

## Tests
Large seeded families (varying coefficients, shifts, functions); L'Hôpital preconditions negative tests;
named regressions for reported limit and derivative derivation gaps; no `Compute exact result` fallback.

## Acceptance
Capability matrix calculus rows (derivatives, limits, tangents) demonstrated or `partial` with reasons.
