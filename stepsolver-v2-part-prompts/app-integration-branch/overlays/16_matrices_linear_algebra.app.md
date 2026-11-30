# Overlay for Part 16 — `app-integration` branch only

Apply this **in addition to** `main-branch/16_matrices_linear_algebra.md`. Math capability described here is generic: implement it on a
branch cut from `main`, merge to `main`, then merge `main` into `app-integration`. The contract pieces (MathJSON heads,
golden cases, capability flags) are committed on `app-integration` only. See `00_BRANCH_SETUP.md`.

## App-integration requirements (F5, B13)
- Matrix expressions (add, subtract, scalar and matrix multiplication, transpose, inverse) must return matrices;
  the probe `matrix(...)*matrix(...)` returned `unsolved`. `inverse`, `rank`, `rref`, `eigenvalues` become reachable
  from MathJSON (`Determinant`, `Inverse`, `Transpose` heads, list-of-lists shape; Part 30).
- 8x8 limit enforced by `validate_query`; non-square/singular inputs report `singular` or `invalid_input` properly.
- Golden `matrix_01`, `determinant_01`; flags `matrix`, `determinant`.
