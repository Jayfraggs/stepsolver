# Overlay for Part 07 — `app-integration` branch only

Apply this **in addition to** `main-branch/07_complex_numbers.md`. Math capability described here is generic: implement it on a
branch cut from `main`, merge to `main`, then merge `main` into `app-integration`. The contract pieces (MathJSON heads,
golden cases, capability flags) are committed on `app-integration` only. See `00_BRANCH_SETUP.md`.

## App-integration requirements (F3, B13)
- `(2+i)(3-i)` must give `7 + i`: reduce powers of `i` everywhere (currently `-(i^2)+i+6`).
- Multiply/divide/add complex numbers to `a+bi`; `Conjugate` head and conjugate step; modulus `|3+4i| = 5`.
- A variable named `z` stays an ordinary symbol; `i` is the imaginary unit (MathJSON `ImaginaryUnit`).
- Flags `complex`, `conjugate`; golden `complex_01..03`.
