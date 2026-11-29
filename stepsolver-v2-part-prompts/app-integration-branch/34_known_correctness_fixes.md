# Part 34 — Known correctness issues (B13) — verify first, then fix

**Branch:** the engine fixes (items 1–4) are generic bugs: fix them on `main`, then merge `main` into `app-integration`. The golden regression entries (item 5) are `app-integration` only.

**Goal:** remove wrong answers the app would show. **Depends on:** 30, 33. **Reference:** work list B13, Appendix C.
The probes used guessed ASCII syntax, so **reproduce each one first** with correct syntax/MathJSON; some may be
the probe's fault. Record the reproduction in the report.

## Items
1. `(2+I)*(3-I)` must give `7 + I` (currently `-(i ^ 2) + i + 6`: powers of `i` not reduced). Fix in Part 07's
   complex normalisation; add division, conjugate and modulus checks.
2. Inequality `2x+3>7` must give `x > 2` (currently "No solution" through `solve(... > ...)`). Confirm whether
   `solve_inequality` is the intended entry point and that MathJSON inference reaches it (Part 30); fix in Part 11.
3. Matrix product returns a matrix (currently `unsolved`: "a sequence is only valid where an operation expects
   one"). Fix in Part 16 with the MathJSON list-of-lists shape.
4. ODE notation (`y'=2x`, `dy/dx = 2x`): either parses into `dsolve` or is reported `unsolved` with a reason code
   (currently a bare `ParseError` on `'`). Full feature work is Part 22/F8.
5. Each becomes a **permanent regression case** in the golden file (Part 33).

## Acceptance
Each fix has a failing-then-passing test, a golden entry, and a changelog line.
