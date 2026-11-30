# Part 12 — Trigonometry and angles

**Goal:** angle tools, exact trig, identities, equations and triangle solving.
**Depends on:** 06, 10.

## Build
- **Angles:** degrees/radians/gradians/DMS conversions with exact multiples of pi; classify (acute, right,
  obtuse, straight, reflex); complementary/supplementary; **coterminal and reference angles**; quadrant.
- **Exact values:** special-angle table, unit-circle derivation steps, inverse trig principal ranges.
- **Periodicity:** period, amplitude, phase shift, vertical shift from `a*sin(b(x-c))+d` forms.
- **Identities:** (a) *verify* an identity (symbolic + seeded numeric check with excluded points), and
  (b) *prove* by transforming one side with named rules (reciprocal, quotient, Pythagorean, double/half angle,
  sum/difference, product-to-sum) using a deterministic, depth-bounded best-first search; failure returns
  `unsupported`, never a fabricated proof.
- **Trig equations:** `sin x = k`, `cos x = k`, `tan x = k`, equations in one trig function of a linear argument,
  quadratic in sin/cos, factorable products, identity-reducible forms; **general solution** (with `k` integer) and
  solutions in a requested interval; no-solution when |k|>1; domain/extraneous checks where division or squaring
  occurs.
- **Triangles:** right-triangle trig, special triangles, law of sines (including the **ambiguous SSA case with
  0/1/2 solutions**), law of cosines, area formulas (1/2 ab sin C, Heron); validity checks (triangle inequality).
- Angle-mode correctness everywhere (test G-08).

## Tests
- Special-angle exhaustive table; reference/coterminal property tests.
- Identity prover against a corpus of true identities and a corpus of near-miss false ones.
- Equation solutions substituted back at high precision over several periods; SSA branch coverage.

## Acceptance
Capability matrix trigonometry rows demonstrated; supported identity rule list documented.
