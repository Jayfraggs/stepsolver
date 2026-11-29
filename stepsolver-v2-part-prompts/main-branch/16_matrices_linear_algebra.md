# Part 16 — Matrices and linear algebra

**Goal:** exact matrix toolkit with explained steps.
**Depends on:** 04, 08.

## Operations
Add, subtract, scalar multiply, multiply (dimension checks; show the row-by-column dot products), transpose,
integer powers, trace, **determinant** (2x2, 3x3 cofactor expansion, row reduction for NxN; two methods via Part 08),
**inverse** (adjugate for 2x2/3x3, Gauss-Jordan generally), rank, RREF, null space, eigenvalues and eigenvectors
(characteristic polynomial; exact where possible, approximate and labelled otherwise), matrix equations `AX=B`,
linear systems via matrices (Gauss-Jordan, Cramer) with unique / infinite (parametric) / no-solution outcomes,
**singular-matrix** handling with explanatory steps (det = 0 shown, no inverse), basic LU, linear independence/
span checks (stretch).

## Rules
- Exact rational arithmetic by default; decimals only when requested.
- Dimension mismatches return an explained `error`, not an exception.
- Matrix payload is structured rows/columns data plus LaTeX/ASCII views.

## Tests
- Property tests with random integer matrices: `det(AB)=det(A)det(B)`, `A*inv(A)=I`, rank-nullity,
  eigen-equation `Av=λv`.
- Singular, non-square and zero-matrix edge cases; method agreement (cofactor vs row reduction).

## Acceptance
Capability matrix matrices row demonstrated; Part 10 systems can now offer the matrix method.
