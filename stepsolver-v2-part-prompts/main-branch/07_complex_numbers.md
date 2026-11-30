# Part 07 — Complex numbers

**Goal:** full complex toolkit with explicit domain semantics (fixes the "real vs complex" class of bugs).
**Depends on:** 04, 06.

## Operations
- Arithmetic (+, −, ×, ÷ with conjugate multiplication shown), powers (including large integer powers via
  polar/De Moivre), reciprocal, real/imaginary parts, conjugate, modulus, argument (principal value, state the
  branch), square roots of complex numbers.
- Forms: rectangular, polar (`r cis θ`), exponential (`r e^{iθ}`); conversions with exact angles where possible
  and decimals otherwise; degree and radian output.
- Complex-plane data: point(s), vectors, conjugate/modulus annotations as scene data (Part 15/25 consume it).
- Roots of unity and nth roots of a complex number (all roots listed with angles).
- Equations over complex numbers: linear, quadratic (negative discriminant), polynomial roots, `z^n = w`,
  `|z - a| = r` (locus description), equations with conjugates (split into real/imaginary parts).
- **Domain semantics:** `solve(x^2+4=0, x)` real domain -> `no_solution` with a step explaining the negative
  square; complex domain -> `±2i`. Default `AUTO` returns the real result and attaches complex roots as a labelled
  secondary result.

## Rules
- Domain is a visible part of the result. Never return complex values from a real-domain query as the primary answer.
- Branch choices (principal argument, principal square root) are stated in the explanation.

## Tests
- Fuzz: algebraic identities (`|zw|=|z||w|`, `conj(zw)=conj(z)conj(w)`, De Moivre) at high precision.
- Equation checks by substitution; polar<->rectangular round trip; the real/complex matrix for the C15-style case.

## Acceptance
Capability matrix "Complex numbers" row demonstrated; domain behaviour documented in `docs/domains.md`.
