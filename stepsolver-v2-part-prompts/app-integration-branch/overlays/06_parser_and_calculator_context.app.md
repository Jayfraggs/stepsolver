# Overlay for Part 06 — `app-integration` branch only

Apply this **in addition to** `main-branch/06_parser_and_calculator_context.md`. Math capability described here is generic: implement it on a
branch cut from `main`, merge to `main`, then merge `main` into `app-integration`. The contract pieces (MathJSON heads,
golden cases, capability flags) are committed on `app-integration` only. See `00_BRANCH_SETUP.md`.

## App-integration requirements
- `e` is Euler's constant and `ExponentialE` maps to it (D3); document it in `docs/syntax.md`.
- The parser (ASCII) and the MathJSON reader (Part 30) must agree on semantics: `-3^2 = -9` (unary minus binds
  looser than power), `2 1/3` in mixed-number context = `2 + 1/3`.
- Add `y'` handling hooks only as far as Part 22 requires; unsupported notation returns a structured error,
  never a bare exception.

## App restriction on angle semantics (D6, B11) — overrides the core angle-mode behaviour on this branch
Bare trig arguments are radians; `x°` converts at parse time to `x*pi/180` exactly; DMS `a°b′c″` = `a + b/60 + c/3600`
degrees; `rad` is a no-op unit marker; `options.angle_mode` accepts only `"rad"` (`"deg"`/`"grad"` -> `invalid_input`).
Golden `degrees_01` and `dms_01` (flags `degrees`, `dms`).
