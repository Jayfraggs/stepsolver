# Overlay for Part 12 — `app-integration` branch only

Apply this **in addition to** `main-branch/12_trigonometry_and_angles.md`. Math capability described here is generic: implement it on a
branch cut from `main`, merge to `main`, then merge `main` into `app-integration`. The contract pieces (MathJSON heads,
golden cases, capability flags) are committed on `app-integration` only. See `00_BRANCH_SETUP.md`.

## App-integration requirements (F1)
Today only sin/cos/tan, asin/acos/atan, sinh/cosh/tanh and asinh exist. Add `cot`, `sec`, `csc`, `arccot`, `arcsec`,
`arccsc`, `coth`, `sech`, `csch`, `arcosh`, `artanh`, `arcoth`, `arsech`, `arcsch`: functions, evaluation at exact
special angles, simplification rules, derivative and integral rules, step rules with stable ids, MathJSON heads,
LaTeX output, golden cases per family. Flags: `trig` (sin cos tan), `trig_inverse`, `hyperbolic`,
`hyperbolic_inverse`, and the new `trig_reciprocal` (D1). Unsupported heads must report `unsolved` +
`unsupported_function` naming the head.

## App restriction on angle semantics
Use the radians-only rule from the Part 06 overlay (no angle-mode switch in v1, D6); test G-08 still applies.
