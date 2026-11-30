# Overlay for Part 20 — `app-integration` branch only

Apply this **in addition to** `main-branch/20_calculus_derivatives_limits_tangents.md`. Math capability described here is generic: implement it on a
branch cut from `main`, merge to `main`, then merge `main` into `app-integration`. The contract pieces (MathJSON heads,
golden cases, capability flags) are committed on `app-integration` only. See `00_BRANCH_SETUP.md`.

## App-integration requirements (F13, F14, D2)
- Canonical MathJSON for `d/dx`, `d/d□`, `dⁿ/d□ⁿ` (Part 30); nth-derivative and arbitrary-variable
  differentiation with steps; partial derivatives defined or declared unsupported. Flags `derivative`,
  `derivative_var`, `derivative_nth`.
- Limits with a side marker, limits at ±∞, L'Hôpital and standard-limit steps. **D2 default:** a one-sided infinite
  limit is an `exact` result `oo`/`-oo`; a two-sided limit that does not exist (`1/x` at 0) is `divergent`. Update
  golden `limit_02/03`. Flags `limit`, `limit_one_sided`, `infinity`.
