# Part 08 — Multi-method framework

**Goal:** Photomath-style "choose another method" with every method independently verified.
**Depends on:** 02, 03.

**Adopting existing code:** several alternative routes already exist (e.g. reciprocal-quadratic, exponential/
logarithmic and radical equation modules, integration techniques). Wrap them as `Method`s instead of rewriting.

## Build
- `Method` protocol: `id`, `title`, `applies(query, ctx) -> Applicability(yes | no, reason)`,
  `derive(query, ctx) -> Derivation` (steps + result). Registry with per-family ordering and a default pick
  that is the simplest applicable classroom method.
- Results list `alternative_methods` (ids/titles only, cheap). `explain(query, method=id)` produces that route.
- **Only show methods that genuinely apply** (e.g. no "factoring" for an unfactorable quadratic over the rationals).
- **Cross-validation:** in test mode and optionally at runtime, compute all applicable methods and require equal
  final answers (modulo equivalence). A disagreement is an internal-consistency failure.
- **Numerical methods** are methods too (Newton, bisection, secant, fixed point): they state the initial guess,
  tolerance and iteration count, produce `approximate` status, and never claim exactness.
- Method catalogue stubs that later parts fill: quadratics (factoring, completing the square, formula,
  graph/roots), linear systems (substitution, elimination, matrices/Cramer, graphing), inequalities (sign chart,
  graph), trig equations (unit circle, identities), integrals (substitution, by parts, partial fractions),
  limits (direct, algebraic, L'Hôpital, series), LCM/GCD (factorisation, Euclid), determinants (cofactor, row
  reduction).
- Document how to add a method (`docs/adding-a-method.md`) with a worked example.

## Tests
- Registry contract tests (every method has id, title, applicability reasons, derivation verified).
- Agreement tests across all registered methods for the seeded corpus.
- Newton/bisection output labelling and convergence-failure handling.

## Acceptance
At least two real families (LCM/GCD and quadratics) use the framework end to end; others adopt it in later parts.
