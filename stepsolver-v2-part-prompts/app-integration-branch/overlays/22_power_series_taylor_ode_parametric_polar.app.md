# Overlay for Part 22 — `app-integration` branch only

Apply this **in addition to** `main-branch/22_power_series_taylor_ode_parametric_polar.md`. Math capability described here is generic: implement it on a
branch cut from `main`, merge to `main`, then merge `main` into `app-integration`. The contract pieces (MathJSON heads,
golden cases, capability flags) are committed on `app-integration` only. See `00_BRANCH_SETUP.md`.

## App-integration requirements (F8)
Parse derivative notation (`y'`, `dy/dx`, `dx`, `dy`) into `dsolve` and make `Operation.DSOLVE` reachable from
MathJSON. First-order separable/linear/exact steps at minimum; the general solution uses a documented
arbitrary-constant name (golden accepts any); unsupported ODE classes -> `unsolved` with a `reason_code`.
Golden `ode_01`, `ode_02`; flag `ode`.
