# Overlay for Part 21 — `app-integration` branch only

Apply this **in addition to** `main-branch/21_calculus_integrals_area.md`. Math capability described here is generic: implement it on a
branch cut from `main`, merge to `main`, then merge `main` into `app-integration`. The contract pieces (MathJSON heads,
golden cases, capability flags) are committed on `app-integration` only. See `00_BRANCH_SETUP.md`.

## App-integration requirements (F16)
Improper integrals report `divergent` (`∫₀^∞ 1/x dx`, golden `status_divergent_01`); substitution and by-parts step
rule ids stay stable and documented in `docs/rule-ids.md`. Golden `integral_01` (compare `antiderivative`),
`integral_02`; flags `integral`, `integral_definite`.
