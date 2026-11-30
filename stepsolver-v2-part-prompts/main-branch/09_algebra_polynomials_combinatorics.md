# Part 09 — Algebra, polynomials, rational expressions, combinatorics

**Goal:** reliable algebra with preserved restrictions and full classroom derivations.
**Depends on:** 04, 08.

## Operations
- **Simplify / cancel with restrictions:** `(x^2-1)/(x-1)` simplifies to `x+1` **with `x != 1` kept**
  (result view and graph hole in Part 14). Covers the reported cancellation, denesting and restriction gaps.
- Radical simplification and **denesting** (`sqrt(a ± b*sqrt(c))`) where valid; rationalising with conjugates.
- Exponent and logarithm laws as named rules; absolute-value simplification with case splits.
- **Polynomials:** add, multiply, expand (binomial/FOIL/distribution as separate rules), **factor**: GCF,
  grouping, difference of squares, perfect-square trinomial, sum/difference of cubes, trinomial `ax^2+bx+c`
  (ac-method), rational root theorem; state irreducibility over the rationals honestly.
- **Division:** long division and synthetic division, remainder and factor theorems.
- **Partial fractions:** proper/improper, distinct, repeated and irreducible-quadratic factors, with the
  coefficient-solving shown (not just the final decomposition).
- **Rational expressions:** add/subtract/multiply/divide with LCD and domain tracking.
- **Proportions:** solve `a/b = c/d` by cross multiplication with restrictions; direct/inverse variation.
- **Binomial theorem:** full expansion, k-th term, coefficient extraction, Pascal row.
- **Factorials and counting:** factorial, permutations, combinations, variations with/without repetition, with
  formula substitution steps.
- **Mathematical induction:** template-based proofs for sum formulas, divisibility and simple inequalities;
  anything outside the templates returns `unsupported`, not a fake proof.
- Discriminant analysis and root-nature classification.

## Tests
- Reported failure classes (cancellation, denesting, restriction) as named regressions.
- Property: expand(factor(p)) == p; partial-fraction recombination == original; polynomial division
  `p = q*d + r` with `deg r < deg d`.
- Counting identities (`C(n,k)=C(n,n-k)`, Pascal) and small brute-force enumeration oracles.

## Acceptance
Capability matrix algebra/polynomial/combinatorics rows demonstrated or explicitly `partial` with reasons.
